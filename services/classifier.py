"""情感分类模��"""
import re
from typing import List, Tuple
from services.gemini_client import GeminiClient


class CommentClassifier:
    """评论情感分类器"""

    CLASSIFY_PROMPT = """你是一个评论情感分析专家。请判断以下评论的情感倾向。

评论原文：{comment}
提取的关键词列表：{keywords}

请直接回复以下三个选项之一：
- 好评：如果评论表达了正面、满意、推荐的情感
- 差评：如果评论表达了负面、不满意、批评的情感
- 未分类：如果无法判断或情感中性

只回复选项名称，不要有其他内容。"""

    def __init__(self, gemini_api_base: str, gemini_api_key: str,
                 top_n: int = 5, model: str = "gemini-3-flash"):
        """
        初始化分类器

        Args:
            gemini_api_base: Gemini API基础URL
            gemini_api_key: Gemini API密钥
            top_n: 关键词数量
            model: 模型名称
        """
        self.client = GeminiClient(
            api_base=gemini_api_base,
            api_key=gemini_api_key,
            model=model
        )
        self.top_n = top_n

    def classify_single(self, comment: str, keywords: List[str] = None) -> str:
        """
        分类单条评论

        Args:
            comment: 评论原文
            keywords: 关键词列表（可选）

        Returns:
            情感分类结果: "好评" | "差评" | "未分类"
        """
        if not keywords:
            keywords = []

        prompt = self.CLASSIFY_PROMPT.format(
            comment=comment,
            keywords=", ".join(keywords) if keywords else "无"
        )

        try:
            response = self.client.chat(prompt)
            return self._parse_sentiment(response)
        except Exception as e:
            print(f"分类失败: {e}")
            return "未分类"

    def _parse_sentiment(self, response: str) -> str:
        """解析LLM返回的情感结果"""
        response = response.strip()

        # 检查响应中是否包含关键词
        if "好评" in response:
            return "好评"
        elif "差评" in response:
            return "差评"
        else:
            return "未分类"

    def classify_batch(self, items: List[Tuple[str, List[str]]],
                       batch_size: int = 50) -> List[Tuple[str, List[str], str]]:
        """
        批量分类

        Args:
            items: 评论列表 [(评论原文, 关键词列表)]
            batch_size: 每批多少条处理

        Returns:
            分类结果列表 [(评论原文, 关键词列表, 情感分类)]
        """
        results = []

        for i, (comment, keywords) in enumerate(items):
            sentiment = self.classify_single(comment, keywords)
            results.append((comment, keywords, sentiment))

            # 进度显示
            if (i + 1) % batch_size == 0:
                print(f"分类进度: {i + 1}/{len(items)}")

        print(f"分类完成: {len(items)}/{len(items)}")
        return results
