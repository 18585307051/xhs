"""Gemini API客户端"""
import requests
from typing import Optional
import time


class GeminiClient:
    """Gemini API客户端"""

    def __init__(self, api_base: str, api_key: str, model: str = "gemini-3-flash",
                 max_retries: int = 3, timeout: int = 60):
        """
        初始化Gemini客户端

        Args:
            api_base: API基础URL
            api_key: API密钥
            model: 模型名称
            max_retries: 最大重试次数
            timeout: 请求超时时间（秒）
        """
        self.api_base = api_base.rstrip('/')
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.timeout = timeout

    def chat(self, message: str, system_prompt: Optional[str] = None) -> str:
        """
        发送聊天请求

        Args:
            message: 用户消息
            system_prompt: 系统提示（可选）

        Returns:
            模型回复内容
        """
        url = f"{self.api_base}/chat/completions"

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": message})

        payload = {
            "model": self.model,
            "messages": messages
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
            except requests.Timeout:
                last_error = Exception(f"请求超时 (attempt {attempt + 1}/{self.max_retries})")
                time.sleep(1)
            except requests.RequestException as e:
                last_error = Exception(f"请求失败: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避

        raise last_error or Exception("未知错误")
