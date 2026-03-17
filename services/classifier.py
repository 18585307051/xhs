"""情感分类模块"""
import re
import time
from typing import List, Tuple
from services.gemini_client import GeminiClient
from utils.logger import classifier_logger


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
        classifier_logger.info(f"初始化情感分类器 | api_base={gemini_api_base} | model={model}")

        self.client = GeminiClient(
            api_base=gemini_api_base,
            api_key=gemini_api_key,
            model=model
        )
        self.top_n = top_n

        classifier_logger.debug("情感分类器初始化完成")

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

        classifier_logger.debug(f"开始分类 | 评论: {comment[:50]}... | 关键词: {keywords}")

        prompt = self.CLASSIFY_PROMPT.format(
            comment=comment,
            keywords=", ".join(keywords) if keywords else "无"
        )

        start_time = time.time()

        try:
            response = self.client.chat(prompt)
            result = self._parse_sentiment(response)
            elapsed = time.time() - start_time
            classifier_logger.debug(f"分类完成 | 结果: {result} | 耗时: {elapsed:.2f}秒 | LLM响应: {response[:50] if response else 'N/A'}...")
            return result
        except Exception as e:
            elapsed = time.time() - start_time
            classifier_logger.error(f"分类失败 | 错误: {e} | 耗时: {elapsed:.2f}秒")
            return "未分类"

    def _parse_sentiment(self, response: str) -> str:
        """解析LLM返回的情感结果"""
        if not response:
            classifier_logger.warning("LLM响应为空")
            return "未分类"

        response = response.strip()

        # 检查响应中是否包含关键词
        if "好评" in response:
            return "好评"
        elif "差评" in response:
            return "差评"
        else:
            classifier_logger.debug(f"无法解析情感 | 原始响应: {response}")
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
        classifier_logger.info(f"开始批量分类 | 总数: {len(items)} | 批次大小: {batch_size}")

        results = []
        start_time = time.time()

        for i, (comment, keywords) in enumerate(items):
            sentiment = self.classify_single(comment, keywords)
            results.append((comment, keywords, sentiment))

            # 进度显示
            if (i + 1) % batch_size == 0:
                elapsed = time.time() - start_time
                rate = (i + 1) / elapsed if elapsed > 0 else 0
                classifier_logger.info(f"批量分类进度 | {i + 1}/{len(items)} | 已用时: {elapsed:.1f}秒 | 速度: {rate:.1f}条/秒")

        elapsed = time.time() - start_time

        # 统计结果
        positive = sum(1 for r in results if r[2] == '好评')
        negative = sum(1 for r in results if r[2] == '差评')
        unclassified = len(results) - positive - negative

        classifier_logger.info(f"批量分类完成 | 总数: {len(items)} | 好评: {positive} | 差评: {negative} | 未分类: {unclassified} | 总耗时: {elapsed:.2f}秒")

        return results
