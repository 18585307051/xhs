"""关键词提取模块"""
import jieba
import jieba.analyse
from typing import List, Tuple, Optional
from services.gemini_client import GeminiClient


class KeywordExtractor:
    """关键词提取器 - jieba + LLM精炼"""

    # 停用词列表
    STOPWORDS = {
        '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
        '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
        '自己', '这', '那', '有', '个', '里', '为', '什么', '他', '她', '它', '们',
        '这个', '那个', '这些', '那些', '这里', '那里', '怎么', '真的', '可以', '还是',
        '但是', '因为', '所以', '如果', '虽然', '而且', '或者', '然后', '已经', '一下',
        '一点', '比较', '非常', '特别', '真的', '觉得', '感觉', '知道', '一下', '一些',
        '的话', '这种', '那种', '这么', '那么', '多', '少', '大', '小', '高', '低','混动',
        '电动','油车','充电','电池'
    }

    LLM_REFINE_PROMPT = """请从以下评论中提取最重要的3-5个关键词，这些关键词应该能够反映评论的核心内容。
jieba初步提取的关键词有：{keywords_str}

评论原文：{comment}

请直接返回关键词，用逗号分隔，不要有其他内容。"""

    def __init__(self, gemini_api_base: str = None, gemini_api_key: str = None,
                 top_n: int = 5, model: str = "gemini-3-flash"):
        """
        初始化关键词提取器

        Args:
            gemini_api_base: Gemini API基础URL（可选）
            gemini_api_key: Gemini API密钥（可选）
            top_n: 提取关键词数量
            model: 模型名称
        """
        self.top_n = top_n
        self.llm_client = None

        if gemini_api_base and gemini_api_key:
            self.llm_client = GeminiClient(
                api_base=gemini_api_base,
                api_key=gemini_api_key,
                model=model
            )

    def extract_by_jieba(self, text: str, top_n: int = None) -> List[str]:
        """
        使用jieba提取关键词

        Args:
            text: 文本内容
            top_n: 提取数量

        Returns:
            关键词列表
        """
        if not text or not text.strip():
            return []

        top_n = top_n or self.top_n

        # 使用TF-IDF算法提取关键词
        keywords = jieba.analyse.extract_tags(
            text,
            topK=top_n,
            withWeight=False,
            allowPOS=('n', 'vn', 'v', 'a', 'an', 'nz')  # 名词、动名词、动词、形容词
        )

        # 过滤停用词
        keywords = [k for k in keywords if k not in self.STOPWORDS]

        return keywords

    def refine_by_llm(self, comment: str, keywords: List[str]) -> List[str]:
        """
        使用LLM精炼关键词

        Args:
            comment: 评论原文
            keywords: jieba提取的关键词

        Returns:
            精炼后的关键词列表
        """
        if not self.llm_client:
            return keywords

        if not keywords:
            keywords = []

        keywords_str = ", ".join(keywords) if keywords else "无"

        prompt = self.LLM_REFINE_PROMPT.format(
            comment=comment,
            keywords_str=keywords_str
        )

        try:
            response = self.llm_client.chat(prompt)
            # 解析LLM返回的关键词
            refined = [k.strip() for k in response.split(',') if k.strip()]
            return refined[:self.top_n] if refined else keywords
        except Exception as e:
            print(f"LLM精炼失败: {e}")
            return keywords

    def extract_single(self, comment: str, use_llm: bool = False) -> List[str]:
        """
        提取单条评论的关键词

        Args:
            comment: 评论内容
            use_llm: 是否使用LLM精炼

        Returns:
            关键词列表
        """
        keywords = self.extract_by_jieba(comment)

        if use_llm and self.llm_client:
            keywords = self.refine_by_llm(comment, keywords)

        return keywords

    def extract_batch(self, comments: List[str], use_llm: bool = False,
                      progress_callback=None) -> List[Tuple[str, List[str]]]:
        """
        批量提取关键词

        Args:
            comments: 评论列表
            use_llm: 是否使用LLM精炼
            progress_callback: 进度回调函数

        Returns:
            [(评论原文, 关键词列表), ...]
        """
        results = []

        for i, comment in enumerate(comments):
            keywords = self.extract_single(comment, use_llm)
            results.append((comment, keywords))

            if progress_callback:
                progress_callback(i + 1, len(comments))

        return results
