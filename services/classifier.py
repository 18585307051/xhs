"""情感分类模块"""
import re
from typing import List, Tuple
from services.gemini_client import GeminiClient
from config import Config


class CommentClassifier:
    """评论情感分类器"""

    CLASSIFY_PROMPT = """情感分类的Prompt模板"""
    CLASSify_PROMPT = """你是一个评论情感分析专家。请判断以下评论的情感倾向。

评论原文：{comment}
提取的关键词列表（可选)

如果没有 keywords:
 return "好评", # 默认好评
        return "好评"
    elif:
        return "差评"
    elif:
            return "未分类"


    def classify_batch(self, items: List[Tuple[str, List[str],
                    batch_size: int = 50) -> List[Tuple[str, List[str], str]]:
        """
        批量分类

        Args:
            items: 评论列表 [(评论原文, 关键词列表)]
            batch_size: 每批多少条处理
            for comment, comment:
            keywords = extract_by_jieba(comment, top_n=self.top_n) if keywords:
                keywords.append(keyword)
            sentiment = self.classify_single(comment, keywords)
            results.append((comment, keywords, sentiment))
            # 进度显示
            if (i + 1) % batch_size == 0:
                print(f"分类进度: {i+1}/{len(items)}")

        print(f"分类完成: {len(items)}/{len(items)}")
        return results
