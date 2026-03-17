"""小红书爬虫模块"""
import time
import re
from typing import List, Dict, Any, Optional
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext
from config import Config
from models.database import Database
from utils.logger import crawler_logger


class XHSCrawler:
    """小红书爬虫 - 使用Playwright模拟浏览器"""

    BASE_URL = "https://www.xiaohongshu.com"

    def __init__(self, cookie: str, max_works: int = 200,
                 comments_per_work: int = 50, headless: bool = True,
                 db: Database = None, task_id: int = None):
        """
        初始化爬虫

        Args:
            cookie: 小红书cookie字符串
            max_works: 最大爬取作品数
            comments_per_work: 每个作品最大评论数
            headless: 是否无头模式运行
            db: 数据库实例（可选）
            task_id: 任务ID（可选）
        """
        self.cookie = cookie
        self.max_works = max_works
        self.comments_per_work = comments_per_work
        self.headless = headless
        self.db = db
        self.task_id = task_id

        # 解析cookie为字典
        self.cookies_dict = self._parse_cookie(cookie)

        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

        crawler_logger.info(f"爬虫初始化 | task_id={task_id} | max_works={max_works} | comments_per_work={comments_per_work} | headless={headless}")

    def _parse_cookie(self, cookie_str: str) -> List[Dict[str, str]]:
        """解析cookie字符串为Playwright格式"""
        cookies = []
        cookie_count = 0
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
                cookie_count += 1
        crawler_logger.debug(f"解析Cookie完成 | 共{cookie_count}个Cookie项")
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
        crawler_logger.info(f"启动浏览器 | headless={self.headless}")
        start_time = time.time()

        browser = playwright.chromium.launch(headless=self.headless)
        crawler_logger.debug(f"浏览器启动成功 | 耗时{time.time()-start_time:.2f}秒")

        context = browser.new_context()
        crawler_logger.debug("创建浏览器上下文")

        context.add_cookies(self.cookies_dict)
        crawler_logger.debug(f"添加Cookie | 共{len(self.cookies_dict)}个")

        page = context.new_page()
        crawler_logger.debug("创建新页面")

        return browser, context, page

    def search(self, keyword: str, page: Page) -> List[Dict[str, Any]]:
        """
        搜索小红书

        Args:
            keyword: 搜索关键词
            page: Playwright页面对象

        Returns:
            作品列表
        """
        search_url = f"{self.BASE_URL}/search_result?keyword={keyword}"
        crawler_logger.info(f"开始搜索 | 关键词: {keyword}")
        crawler_logger.debug(f"搜索URL: {search_url}")

        start_time = time.time()
        page.goto(search_url, wait_until='networkidle', timeout=60000)
        load_time = time.time() - start_time
        crawler_logger.info(f"搜索页面加载完成 | 耗时{load_time:.2f}秒")

        # 等待搜索结果加载
        time.sleep(3)
        crawler_logger.debug("等待搜索结果渲染 | 3秒")

        # 滚动加载更多结果
        works = []
        last_count = 0
        scroll_times = 0
        max_scrolls = 20

        crawler_logger.info(f"开始解析搜索结果 | 最大滚动次数: {max_scrolls}")

        while len(works) < self.max_works and scroll_times < max_scrolls:
            # 解析笔记卡片
            sections = page.query_selector_all('section.note-item')
            crawler_logger.debug(f"找到 {len(sections)} 个笔记卡片")

            new_works = 0
            for sec in sections:
                try:
                    hidden_link = sec.query_selector('a[href*="/explore/"]')
                    if not hidden_link:
                        continue

                    href = hidden_link.get_attribute('href') or ''
                    work_id = self._parse_work_id(href)
                    if not work_id or any(w['id'] == work_id for w in works):
                        continue

                    # 获取标题
                    title = ''
                    title_elem = sec.query_selector('.title span, .footer .title span')
                    if title_elem:
                        title = title_elem.inner_text().strip()

                    # 获取作者
                    author = ''
                    author_link = sec.query_selector('.card-bottom-wrapper a[href*="/user/"]')
                    if author_link:
                        author = author_link.inner_text().strip()

                    works.append({
                        'id': work_id,
                        'title': title,
                        'author': author,
                        'like_count': 0,
                        'url': f"{self.BASE_URL}/explore/{work_id}"
                    })
                    new_works += 1

                    if len(works) >= self.max_works:
                        break

                except Exception as e:
                    crawler_logger.warning(f"解析卡片失败 | 错误: {e}")
                    continue

            crawler_logger.debug(f"本轮新增作品: {new_works} | 当前总数: {len(works)}")

            # 滚动加载更多
            if len(works) == last_count:
                scroll_times += 1
                crawler_logger.debug(f"无新作品 | 滚动次数: {scroll_times}/{max_scrolls}")
            else:
                scroll_times = 0

            last_count = len(works)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(2)

        crawler_logger.info(f"搜索完成 | 关键词: {keyword} | 作品数: {len(works)}")
        return works[:self.max_works]

    def get_comments(self, work_id: str, page: Page, work_title: str = '') -> List[Dict[str, Any]]:
        """
        获取单个作品的评论

        Args:
            work_id: 作品ID
            page: Playwright页面对象
            work_title: 作品标题（用于日志）

        Returns:
            评论列表
        """
        url = f"{self.BASE_URL}/explore/{work_id}"
        crawler_logger.info(f"开始爬取作品 | ID: {work_id} | 标题: {work_title[:30] if work_title else 'N/A'}...")
        crawler_logger.debug(f"作品URL: {url}")

        start_time = time.time()

        try:
            page.goto(url, wait_until='networkidle', timeout=60000)
            load_time = time.time() - start_time
            crawler_logger.debug(f"作品页面加载完成 | 耗时{load_time:.2f}秒")
        except Exception as e:
            crawler_logger.error(f"作品页面加载失败 | work_id={work_id} | 错误: {e}")
            return []

        time.sleep(4)
        comments = []

        scroll_times = 0
        max_scrolls = 10
        last_count = 0

        crawler_logger.debug(f"开始解析评论 | 最大滚动: {max_scrolls} | 每作品最大评论: {self.comments_per_work}")

        while len(comments) < self.comments_per_work and scroll_times < max_scrolls:
            comment_elements = page.query_selector_all(
                '.comments-container [class*="content"], '
                '[class*="commentList"] [class*="content"], '
                '.comment-item [class*="content"], '
                '[class*="parent-comment"] [class*="content"]'
            )

            new_comments = 0
            for elem in comment_elements:
                try:
                    content = elem.inner_text().strip()
                    if content and len(content) > 5 and content not in [c['content'] for c in comments]:
                        if not content.startswith('#') or len(content) < 100:
                            comments.append({
                                'content': content,
                                'work_id': work_id
                            })
                            new_comments += 1
                            crawler_logger.debug(f"获取评论 #{len(comments)} | 内容: {content[:50]}...")

                        if len(comments) >= self.comments_per_work:
                            break
                except Exception as e:
                    crawler_logger.warning(f"解析评论失败 | 错误: {e}")
                    continue

            if len(comment_elements) == 0 or len(comments) == last_count:
                scroll_times += 1
            else:
                scroll_times = 0

            last_count = len(comments)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(1)

        elapsed = time.time() - start_time
        crawler_logger.info(f"作品爬取完成 | work_id={work_id} | 评论数: {len(comments)} | 耗时: {elapsed:.2f}秒")
        return comments[:self.comments_per_work]

    def crawl_all(self, keyword: str, task_id: int = None, progress_callback=None) -> List[Dict[str, Any]]:
        """
        完整爬取流程

        Args:
            keyword: 搜索关键词
            task_id: 任务ID
            progress_callback: 进度回调函数

        Returns:
            所有评论数据
        """
        task_id = task_id or self.task_id
        crawler_logger.info("="*60)
        crawler_logger.info(f"开始爬取任务 | task_id={task_id} | 关键词: {keyword}")
        crawler_logger.info(f"配置参数 | max_works={self.max_works} | comments_per_work={self.comments_per_work}")
        crawler_logger.info("="*60)

        all_data = []
        start_time = time.time()

        with sync_playwright() as p:
            browser, context, page = self._setup_browser(p)

            try:
                # 搜索作品
                if progress_callback:
                    progress_callback(0, self.max_works, f"正在搜索... {keyword}")

                works = self.search(keyword, page)
                total_works = len(works)
                crawler_logger.info(f"搜索结果 | 共找到 {total_works} 个作品")

                if total_works == 0:
                    crawler_logger.warning(f"搜索结果为空 | 关键词: {keyword}")
                    return []

                for i, work in enumerate(works):
                    work_start = time.time()
                    crawler_logger.info(f"处理作品 [{i+1}/{total_works}] | ID: {work['id']} | 标题: {work['title'][:30] if work['title'] else 'N/A'}...")

                    comments = self.get_comments(work['id'], page, work.get('title', ''))
                    crawler_logger.info(f"作品 [{i+1}/{total_works}] 获取到 {len(comments)} 条评论")

                    for j, comment in enumerate(comments):
                        all_data.append({
                            'work_id': work['id'],
                            'work_title': work['title'],
                            'author': work.get('author', ''),
                            'like_count': work.get('like_count', 0),
                            'comment': comment['content']
                        })
                        crawler_logger.debug(f"保存评论 [{j+1}/{len(comments)}] | work_id={work['id']}")

                        if self.db and task_id:
                            self.db.create_work(
                                task_id,
                                work['id'],
                                work['title'],
                                work.get('author', ''),
                                work.get('like_count', 0)
                            )

                    time.sleep(1)
                    work_elapsed = time.time() - work_start
                    crawler_logger.debug(f"作品处理完成 | 耗时: {work_elapsed:.2f}秒")

                    if progress_callback:
                        title_preview = work['title'][:30] if work['title'] else work['id']
                        progress_callback(i + 1, total_works, f"正在爬取: {title_preview}...")

                    if self.db and task_id:
                        self.db.update_work_crawl_status_by_xhs_id(work['id'], 'completed')

            except Exception as e:
                import traceback
                error_detail = traceback.format_exc()
                crawler_logger.error(f"爬取任务失败 | task_id={task_id} | 错误: {e}")
                crawler_logger.exception(f"详细错误信息:\n{error_detail}")

                if self.db and task_id:
                    self.db.update_task_status(task_id, 'failed')
                all_data = []
            finally:
                browser.close()
                crawler_logger.info("浏览器已关闭")

        elapsed = time.time() - start_time
        crawler_logger.info("="*60)
        crawler_logger.info(f"爬取任务完成 | task_id={task_id} | 总评论数: {len(all_data)} | 总耗时: {elapsed:.2f}秒")
        crawler_logger.info("="*60)

        return all_data
