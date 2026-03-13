"""情感分类模块测试"""
import pytest
from unittest.mock import patch, Mock
from services.classifier import CommentClassifier


class TestCommentClassifier:
    """CommentClassifier类测试"""

    @patch('services.classifier.GeminiClient')
    def test_init(self, mock_gemini_class):
        """测试初始化"""
        mock_client = Mock()
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )

        assert classifier is not None
        assert classifier.top_n == 5

    @patch('services.classifier.GeminiClient')
    def test_classify_single_positive(self, mock_gemini_class):
        """测试单条好评分类"""
        mock_client = Mock()
        mock_client.chat.return_value = "好评"
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = classifier.classify_single(
            "这款面膜很温和不刺激皮肤",
            ["温和", "好用"]
        )
        assert result == "好评"

    @patch('services.classifier.GeminiClient')
    def test_classify_single_negative(self, mock_gemini_class):
        """测试单条差评分类"""
        mock_client = Mock()
        mock_client.chat.return_value = "差评"
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = classifier.classify_single(
            "用了之后过敏了，差评评论",
            keywords=["过敏"]
        )
        assert result == "差评"

    @patch('services.classifier.GeminiClient')
    def test_classify_batch(self, mock_gemini_class):
        """测试批量分类"""
        mock_client = Mock()
        # 模拟多次调用返回不同结果
        mock_client.chat.side_effect = ["好评", "差评", "好评"]
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )

        items = [
            ("很好用", ["好用"]),
            ("过敏了", ["过敏"]),
            ("还行", ["还行"])
        ]
        results = classifier.classify_batch(items, batch_size=3)
        assert len(results) == 3
        assert results[0][2] == "好评"
        assert results[1][2] == "差评"
        assert results[2][2] == "好评"

    @patch('services.classifier.GeminiClient')
    def test_parse_sentiment_response(self, mock_gemini_class):
        """测试解析情感响应"""
        mock_client = Mock()
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )

        # 测试各种响应格式
        assert classifier._parse_sentiment("好评") == "好评"
        assert classifier._parse_sentiment("差评") == "差评"
        assert classifier._parse_sentiment("这条评论是好评") == "好评"
        assert classifier._parse_sentiment("我认为是差评") == "差评"
        assert classifier._parse_sentiment("无法判断") == "未分类"

    @patch('services.classifier.GeminiClient')
    def test_classify_single_with_exception(self, mock_gemini_class):
        """测试分类异常处理"""
        mock_client = Mock()
        mock_client.chat.side_effect = Exception("API错误")
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = classifier.classify_single("测试评论", ["测试"])
        assert result == "未分类"
