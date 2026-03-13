"""关键词提取模块测试"""
import pytest
from unittest.mock import patch, Mock
from services.keyword_extractor import KeywordExtractor


class TestKeywordExtractor:
    """KeywordExtractor类测试"""

    def test_init(self):
        """测试初始化"""
        extractor = KeywordExtractor()
        assert extractor is not None

    def test_extract_by_jieba_simple(self):
        """测试jieba关键词提取 - 简单文本"""
        extractor = KeywordExtractor()
        keywords = extractor.extract_by_jieba("这款面膜很温和不刺激皮肤", top_n=3)
        assert len(keywords) <= 3
        assert isinstance(keywords, list)

    def test_extract_by_jieba_with_product_words(self):
        """测试jieba关键词提取 - 产品相关"""
        extractor = KeywordExtractor()
        keywords = extractor.extract_by_jieba(
            "这款保湿面膜非常好用，价格便宜，物流也很快",
            top_n=5
        )
        assert len(keywords) <= 5
        # 应该包含一些关键词
        assert len(keywords) > 0

    def test_extract_by_jieba_empty_text(self):
        """测试空文本"""
        extractor = KeywordExtractor()
        keywords = extractor.extract_by_jieba("", top_n=5)
        assert keywords == []

    def test_extract_by_jieba_short_text(self):
        """测试短文本"""
        extractor = KeywordExtractor()
        keywords = extractor.extract_by_jieba("好用", top_n=5)
        assert isinstance(keywords, list)

    @patch('services.keyword_extractor.GeminiClient')
    def test_refine_by_llm(self, mock_gemini_class):
        """测试LLM精炼关键词"""
        mock_client = Mock()
        mock_client.chat.return_value = "温和,保湿,不刺激"
        mock_gemini_class.return_value = mock_client

        extractor = KeywordExtractor(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = extractor.refine_by_llm(
            "这款面膜很温和不刺激",
            ["温和", "刺激"]
        )

        assert isinstance(result, list)
        mock_client.chat.assert_called_once()

    @patch('services.keyword_extractor.GeminiClient')
    def test_refine_by_llm_empty_keywords(self, mock_gemini_class):
        """测试LLM精炼空关键词"""
        mock_client = Mock()
        mock_client.chat.return_value = ""
        mock_gemini_class.return_value = mock_client

        extractor = KeywordExtractor(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = extractor.refine_by_llm("这是一条评论", [])

        assert isinstance(result, list)

    @patch('services.keyword_extractor.GeminiClient')
    def test_extract_batch(self, mock_gemini_class):
        """测试批量提取"""
        mock_client = Mock()
        mock_client.chat.return_value = "温和,保湿"
        mock_gemini_class.return_value = mock_client

        extractor = KeywordExtractor(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )

        comments = [
            "这款面膜很温和",
            "保湿效果不错"
        ]
        results = extractor.extract_batch(comments, use_llm=False)  # 先不用LLM测试

        assert len(results) == 2
        assert all(len(item) == 2 for item in results)  # (comment, keywords)
