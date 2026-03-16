"""小红书爬虫模块"""
import time
import re
from typing import List, Dict, Any, Optional
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext
from config import Config
from models.database import Database


class XHSCrawler:
    """小红书爬虫 - 使用Playwright模拟浏览器"""

    BASE_URL = "https://www.xiaohongshu.com"

    def __init__(self, cookie: str, max_works: int = 200,
                 comments_per_work: int = 50, headless: bool = True,
                 db: Database = None):
        """
        初始化爬虫

        Args:
            cookie: 小红书cookie字符串
            max_works: 最大爬取作品数
            comments_per_work: 每个作品最大评论数
            headless: 是否无头模式运行
            db: 数据库实例（可选）
        """
        self.cookie = cookie
        self.max_works = max_works
        self.comments_per_work = comments_per_work
        self.headless = headless
        self.db = db

        # 解析cookie为字典
        self.cookies_dict = self._parse_cookie(cookie)

        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    def _parse_cookie(self, cookie_str: str) -> List[Dict[str, str]]:
        """解析cookie字符串为Playwright格式"""
        cookies = []
        for item in cookie_str.split(';'):
            item = item.strip()
            if '=' in item:
                name, value = item.split('=', 1)
                cookies.append({
                    'name': name.strip(),
                    'value': value.strip(),
                    'domain': '.xiaohongshu.com',
                    'path': '/'
                })
        return cookies

    def _parse_work_id(self, url: str) -> Optional[str]:
        """从URL解析作品ID"""
        patterns = [
            r'/explore/([a-zA-Z0-9]+)',
            r'/discovery/item/([a-zA-Z0-9]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def _parse_like_count(self, text: str) -> int:
        """解析点赞数文本为数字"""
        if not text:
            return 0
        text = text.strip().lower()
        try:
            if '万' in text or 'w' in text:
                num = float(re.search(r'[\d.]+', text).group())
                return int(num * 10000)
            elif 'k' in text:
                num = float(re.search(r'[\d.]+', text).group())
                return int(num * 1000)
            else:
                return int(re.search(r'\d+', text).group())
        except:
            return 0

    def _setup_browser(self, playwright) -> tuple:
        """设置浏览器和页面"""
        browser = playwright.chromium.launch(headless=self.headless)
        context = browser.new_context()
        context.add_cookies(self.cookies_dict)
        page = context.new_page()
        return browser, context, page

    def search(self, keyword: str, page: Page) -> List[Dict[str, Any]]:
        """
        搜索小红书

        Args:
            keyword: 搜索关键词
            page: Playwright页面对象

        Returns:
            作品列表 [{'id': ..., 'title': ..., 'author': ..., 'like_count': ..., 'url': ...}, ...]
        """
        search_url = f"{self.BASE_URL}/search_result?keyword={keyword}"
        print(f"正在搜索: {keyword}")
        page.goto(search_url, wait_until='networkidle', timeout=60000)

        # 等待搜索结果加载
        time.sleep(3)

        # 滚动加载更多结果
        works = []
        last_count = 0
        scroll_times = 0
        max_scrolls = 20  # 最多滚动20次

        while len(works) < self.max_works and scroll_times < max_scrolls:
            # 解析笔记卡片 - 使用section.note-item作为容器
            sections = page.query_selector_all('section.note-item')

            for sec in sections:
                try:
                    # 从隐藏链接获取work_id
                    hidden_link = sec.query_selector('a[href*="/explore/"]')
                    if not hidden_link:
                        continue

                    href = hidden_link.get_attribute('href') or ''
                    work_id = self._parse_work_id(href)
                    if not work_id or any(w['id'] == work_id for w in works):
                        continue

                    # 获取标题 - 在.footer .title或.title中
                    title = ''
                    title_elem = sec.query_selector('.title span, .footer .title span')
                    if title_elem:
                        title = title_elem.inner_text().strip()

                    # 获取作者 - 在card-bottom-wrapper中
                    author = ''
                    # 作者通常是第一个链接的文本
                    author_link = sec.query_selector('.card-bottom-wrapper a[href*="/user/"]')
                    if author_link:
                        author = author_link.inner_text().strip()

                    # 获取点赞数
                    likes = 0
                    # 点赞数可能在底部区域
                    like_text = sec.inner_text()
                    # 尝试匹配数字后面跟着"赞"或心形图标

                    works.append({
                        'id': work_id,
                        'title': title,
                        'author': author,
                        'like_count': likes,
                        'url': f"{self.BASE_URL}/explore/{work_id}"
                    })

                    if len(works) >= self.max_works:
                        break

                except Exception as e:
                    print(f"解析卡片失败: {e}")
                    continue

            # 滚动加载更多
            if len(works) == last_count:
                scroll_times += 1
            else:
                scroll_times = 0

            last_count = len(works)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(2)

        return works[:self.max_works]

    def get_comments(self, work_id: str, page: Page) -> List[Dict[str, Any]]:
        """
        获取单个作品的评论

        Args:
            work_id: 作品ID
            page: Playwright页面对象

        Returns:
            评论列表
        """
        url = f"{self.BASE_URL}/explore/{work_id}"
        print(f"正在爬取作品: {work_id}")
        page.goto(url, wait_until='networkidle', timeout=60000)

        # 等待页面加载 - 增加等待时间
        time.sleep(4)

        comments = []

        # 滚动加载评论
        scroll_times = 0
        max_scrolls = 10
        last_count = 0

        while len(comments) < self.comments_per_work and scroll_times < max_scrolls:
            # 解析评论 - 使用更精确的选择器
            # 优先查找评论列表中的内容
            comment_elements = page.query_selector_all(
                '.comments-container [class*="content"], '
                '[class*="commentList"] [class*="content"], '
                '.comment-item [class*="content"], '
                '[class*="parent-comment"] [class*="content"]'
            )

            for elem in comment_elements:
                try:
                    content = elem.inner_text().strip()
                    # 过滤太短的内容和笔记正文
                    if content and len(content) > 5 and content not in [c['content'] for c in comments]:
                        # 排除笔记正文（通常包含话题标签）
                        if not content.startswith('#') or len(content) < 100:
                            comments.append({
                                'content': content,
                                'work_id': work_id
                            })

                        if len(comments) >= self.comments_per_work:
                            break
                except Exception:
                    continue

            # 滚动加载更多评论
            if len(comment_elements) == 0 or len(comments) == last_count:
                scroll_times += 1
            else:
                scroll_times = 0

            last_count = len(comments)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(1)

        return comments[:self.comments_per_work]

    def _parse_comments(self, html: str) -> List[str]:
        """从HTML解析评论（备用方法）"""
        # 使用正则表达式简单提取
        pattern = r'<div[^>]*class="[^"]*content[^"]*"[^>]*>([^<]*)</div>'
        matches = re.findall(pattern, html)
        return [m.strip() for m in matches if m.strip()]

    def crawl_all(self, keyword: str, task_id: int = None, progress_callback=None) -> List[Dict[str, Any]]:
        """
        完整爬取流程

        Args:
            keyword: 搜索关键词
            task_id: 任务ID（用于数据库保存）
            progress_callback: 进度回调函数 (current, total, message)

        Returns:
            所有评论数据
        """
        all_data = []

        with sync_playwright() as p:
            browser, context, page = self._setup_browser(p)

            try:
                # 搜索作品
                if progress_callback:
                    progress_callback(0, self.max_works, f"正在搜索... {keyword}")

                works = self.search(keyword, page)
                total_works = len(works)
                print(f"搜索到 {len(works)} 个作品")

                for i, work in enumerate(works):
                    comments = self.get_comments(work['id'], page)

                    for comment in comments:
                        all_data.append({
                            'work_id': work['id'],
                            'work_title': work['title'],
                            'author': work.get('author', ''),
                            'like_count': work.get('like_count', 0),
                            'comment': comment['content']
                        })

                        if self.db and task_id:
                            # 保存到数据库
                            self.db.create_work(
                                task_id,
                                work['id'],
                                work['title'],
                                work.get('author', ''),
                                work.get('like_count', 0)
                            )

                    # 避免请求过快
                    time.sleep(1)

                    if progress_callback:
                        title_preview = work['title'][:30] if work['title'] else work['id']
                        progress_callback(i + 1, total_works, f"正在爬取: {title_preview}...")

                    if self.db and task_id:
                        # 更新状态
                        self.db.update_work_crawl_status_by_xhs_id(work['id'], 'completed')

            except Exception as e:
                import traceback
                import time as time_module
                error_detail = traceback.format_exc()
                print(f"爬取失败: {e}")
                print(error_detail)

                # 写入错误日志
                with open('crawler_error.log', 'a', encoding='utf-8') as f:
                    f.write(f"\n=== {time_module.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
                    f.write(f"Keyword: {keyword}, Task ID: {task_id}\n")
                    f.write(f"Error: {e}\n")
                    f.write(f"Traceback:\n{error_detail}\n")

                if self.db and task_id:
                    self.db.update_task_status(task_id, 'failed')
                all_data = []
            finally:
                browser.close()

        return all_data
