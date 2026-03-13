"""pytest配置和fixtures"""
import os
import pytest
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def temp_db():
    """临时数据库fixture，用于测试"""
    import tempfile
    from config import Config

    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    original_path = Config.DATABASE_PATH
    Config.DATABASE_PATH = path
    yield path
    Config.DATABASE_PATH = original_path
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture
def mock_gemini_response():
    """Mock Gemini API响应"""
    return "好评"
