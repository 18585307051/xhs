"""Gemini客户端测试"""
import pytest
from unittest.mock import patch, Mock
from services.gemini_client import GeminiClient


class TestGeminiClient:
    """GeminiClient类测试"""

    def test_init(self):
        """测试初始化"""
        client = GeminiClient(
            api_base="http://localhost:8045/v1",
            api_key="test-key"
        )
        assert client.api_base == "http://localhost:8045/v1"
        assert client.api_key == "test-key"

    @patch('services.gemini_client.requests.post')
    def test_chat_success(self, mock_post):
        """测试聊天成功"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "测试回复"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        client = GeminiClient("http://localhost:8045/v1", "test-key")
        result = client.chat("你好")

        assert result == "测试回复"
        mock_post.assert_called_once()

    @patch('services.gemini_client.requests.post')
    def test_chat_with_system_prompt(self, mock_post):
        """测试带系统提示的聊天"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "好评"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        client = GeminiClient("http://localhost:8045/v1", "test-key")
        result = client.chat("评论：很好用", system_prompt="你是情感分析专家")

        assert result == "好评"

    @patch('services.gemini_client.requests.post')
    def test_chat_timeout(self, mock_post):
        """测试超时处理"""
        import requests
        mock_post.side_effect = requests.Timeout()

        client = GeminiClient("http://localhost:8045/v1", "test-key", max_retries=1)

        with pytest.raises(Exception):
            client.chat("你好")

    @patch('services.gemini_client.requests.post')
    def test_chat_retry_on_failure(self, mock_post):
        """测试失败重试"""
        import requests
        # 第一次失败，第二次成功
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "成功"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_post.side_effect = [
            requests.RequestException(),
            mock_response
        ]

        client = GeminiClient("http://localhost:8045/v1", "test-key", max_retries=2)
        result = client.chat("你好")

        assert result == "成功"
        assert mock_post.call_count == 2
