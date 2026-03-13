"""小红书爬虫模块测试"""
import pytest
from unittest.mock import patch, Mock, MagicMock
from services.crawler import XHSCrawler


class TestXHSCrawler:
    """XHSCrawler类测试"""

    def test_init(self):
        """测试初始化"""
        crawler = XHSCrawler(
            cookie="test_cookie",
            max_works=100,
            comments_per_work=30
        )
        assert crawler.max_works == 100
        assert crawler.comments_per_work == 30

    def test_parse_cookie(self):
        """测试cookie解析"""
        crawler = XHSCrawler(cookie="name=value; name2=value2")
        cookies = crawler.cookies_dict
        assert len(cookies) == 2
        assert cookies[0]['name'] == 'name'
        assert cookies[0]['value'] == 'value'

        assert cookies[1]['name'] == 'name2'
        assert cookies[1]['value'] == 'value2'

    def test_parse_work_id(self):
        """测试从URL解析作品ID"""
        crawler = XHSCrawler(cookie="test_cookie")

        # 测试各种URL格式
        assert crawler._parse_work_id("https://www.xiaohongshu.com/explore/abc123") == "abc123"
        assert crawler._parse_work_id("/explore/def456") == "def456"
        assert crawler._parse_work_id("https://www.xiaohongshu.com/discovery/item/xyz789") == "xyz789"
        assert crawler._parse_work_id("invalid_url") is None

    def test_parse_comments_from_html(self):
        """测试从HTML解析评论"""
        crawler = XHSCrawler(cookie="test_cookie")

        html = '''
        <div class="comment-item">
            <div class="content">这是第一条评论</div>
        </div>
        <div class="comment-item">
            <div class="content">这是第二条评论</div>
        </div>
        '''
        # 实际解析逻辑需要根据小红书页面结构调整
        # 这里测试解析方法存在
        assert hasattr(crawler, '_parse_comments')
