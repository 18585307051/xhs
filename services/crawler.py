"""小红书爬虫模块"""
import time
import re
import sys
from typing import List, Dict, Any, Optional
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext
from config import Config, update_llm_config
from models.database import Database
from utils.logger import crawler_logger


class XHSCrawler:
    """小红书爬虫 - 使用Playwright模拟浏览器"""

    BASE_URL = "https://www.xiaohongshu.com"

    def __init__(self, cookie: str, max_works: int = 50,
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

    def _check_login_status(self, page: Page) -> bool:
        """检查登录状态，返回True表示已登录，False表示需要登录"""
        try:
            page_content = page.content()
            page_title = page.title()

            # 检查是否显示"页面不见了"或需要登录
            if "页面不见了" in page_title or "页面不见了" in page_content:
                crawler_logger.warning("检测到Cookie失效 - 页面显示'页面不见了'")
                return False
            if "登录" in page_content and "注册" in page_content:
                # 检查是否有登录弹窗
                login_modal = page.query_selector('[class*="login"], [class*="Login"], .login-container')
                if login_modal:
                    crawler_logger.warning("检测到需要登录")
                    return False

            return True
        except Exception as e:
            crawler_logger.error(f"检查登录状态失败: {e}")
            return True  # 默认认为已登录，继续尝试

    def _wait_for_user_login(self, browser: Browser, context: BrowserContext, page: Page, timeout: int = 60) -> bool:
        """
        等待用户扫码登录

        Args:
            browser: 浏览器实例
            context: 浏览器上下文
            page: 页面对象
            timeout: 超时时间（秒）

        Returns:
            登录成功返回True，超时返回False
        """
        crawler_logger.info("=" * 50)
        crawler_logger.info("Cookie已失效，请在弹出的浏览器窗口中扫码登录")
        crawler_logger.info(f"等待时间: {timeout}秒")
        crawler_logger.info("=" * 50)

        # 打印到控制台（让用户看到）
        print("\n" + "=" * 60)
        print("【需要登录】Cookie已失效，请在浏览器窗口中扫码登录")
        print(f"【等待时间】{timeout}秒内完成登录")
        print("=" * 60 + "\n")

        # 导航到首页，方便用户看到登录入口
        try:
            page.goto("https://www.xiaohongshu.com", wait_until='domcontentloaded', timeout=30000)
        except:
            pass

        # 等待用户登录
        start_time = time.time()
        check_interval = 2  # 每2秒检查一次

        while time.time() - start_time < timeout:
            try:
                # 检查是否登录成功（访问个人主页或检查cookie变化）
                cookies = context.cookies()
                # 检查是否有web_session或a1等关键cookie
                has_session = any(c['name'] in ['web_session', 'a1', 'webId'] for c in cookies)

                if has_session:
                    # 尝试访问一个需要登录的页面验证
                    test_page = context.new_page()
                    try:
                        test_page.goto("https://www.xiaohongshu.com/explore/67e1b72c000000000e03010e",
                                       wait_until='domcontentloaded', timeout=10000)
                        test_content = test_page.content()
                        test_page.close()

                        if "页面不见了" not in test_content:
                            crawler_logger.info("登录成功！正在获取新Cookie...")

                            # 获取新Cookie并更新配置
                            new_cookie_str = '; '.join([f"{c['name']}={c['value']}"
                                                        for c in cookies
                                                        if c['domain'].endswith('xiaohongshu.com')])

                            # 更新配置
                            try:
                                update_llm_config(
                                    api_base=Config.GEMINI_API_BASE,
                                    api_key=Config.GEMINI_API_KEY,
                                    model=Config.GEMINI_MODEL,
                                    cookie=new_cookie_str,
                                    enable_sentiment=Config.ENABLE_SENTIMENT_ANALYSIS
                                )
                                self.cookie = new_cookie_str
                                self.cookies_dict = self._parse_cookie(new_cookie_str)
                                crawler_logger.info("Cookie已更新到配置文件")
                                print("\n【登录成功】Cookie已更新，继续爬取任务...\n")
                            except Exception as e:
                                crawler_logger.error(f"更新Cookie失败: {e}")

                            return True
                    except:
                        if test_page:
                            try:
                                test_page.close()
                            except:
                                pass

            except Exception as e:
                crawler_logger.debug(f"登录检查异常: {e}")

            # 显示剩余时间
            remaining = int(timeout - (time.time() - start_time))
            if remaining % 10 == 0 and remaining > 0:
                print(f"【等待登录】剩余 {remaining} 秒...")

            time.sleep(check_interval)

        crawler_logger.error(f"登录超时（{timeout}秒）")
        print(f"\n【登录超时】{timeout}秒内未完成登录，任务终止\n")
        return False

    def _setup_browser(self, playwright, force_visible: bool = False) -> tuple:
        """
        设置浏览器和页面

        Args:
            playwright: playwright实例
            force_visible: 强制使用可见模式（用于登录）
        """
        use_headless = self.headless and not force_visible
        crawler_logger.info(f"启动浏览器 | headless={use_headless}")
        start_time = time.time()

        browser = playwright.chromium.launch(headless=use_headless)
        crawler_logger.debug(f"浏览器启动成功 | 耗时{time.time()-start_time:.2f}秒")

        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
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
        works = []
        try:
            search_url = f"{self.BASE_URL}/search_result?keyword={keyword}"
            crawler_logger.info(f"开始搜索 | 关键词: {keyword}")
            crawler_logger.debug(f"搜索URL: {search_url}")

            start_time = time.time()
            page.goto(search_url, wait_until='domcontentloaded', timeout=60000)
            load_time = time.time() - start_time
            crawler_logger.info(f"搜索页面加载完成 | 耗时{load_time:.2f}秒")

            # 等待搜索结果加载
            time.sleep(5)
            crawler_logger.debug("等待搜索结果渲染 | 5秒")

            # 检查是否被重定向到登录页
            current_url = page.url
            page_title = page.title()
            crawler_logger.debug(f"当前URL: {current_url} | 标题: {page_title}")

            if "login" in current_url.lower() or "登录" in page_title:
                crawler_logger.warning("检测到需要登录，搜索失败")
                return []

            # 滚动加载更多结果
            works = []
            last_count = 0
            scroll_times = 0
            max_scrolls = 20

            crawler_logger.info(f"开始解析搜索结果 | 最大滚动次数: {max_scrolls}")

            while len(works) < self.max_works and scroll_times < max_scrolls:
                # 解析笔记卡片
                try:
                    sections = page.query_selector_all('section.note-item')
                except Exception as e:
                    crawler_logger.warning(f"查询元素失败(可能页面已导航): {e}")
                    break

                crawler_logger.debug(f"找�� {len(sections)} 个笔记卡片")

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

                    # 如果连续3次滚动都没有新作品，且总数为0，可能是需要登录
                    if scroll_times >= 3 and len(works) == 0:
                        crawler_logger.warning("连续多次无结果，可能需要登录")
                        break
                else:
                    scroll_times = 0

                last_count = len(works)
                try:
                    page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                except:
                    crawler_logger.warning("滚动失败，页面可能已导航")
                    break
                time.sleep(2)

            crawler_logger.info(f"搜索完成 | 关键词: {keyword} | 作品数: {len(works)}")
            return works[:self.max_works]
        except Exception as e:
            crawler_logger.warning(f"搜索过程发生异常: {e}")
            return works  # 返回已找到的作品（可能为空）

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
            page.goto(url, wait_until='domcontentloaded', timeout=60000)
            load_time = time.time() - start_time
            crawler_logger.debug(f"作品页面加载完成 | 耗时{load_time:.2f}秒")
        except Exception as e:
            crawler_logger.error(f"作品页面加载失败 | work_id={work_id} | 错误: {e}")
            return []

        time.sleep(4)

        # 检查是否被重定向到登录页
        try:
            current_url = page.url
            page_title = page.title()
            if "login" in current_url.lower() or "页面不见了" in page_title:
                crawler_logger.warning(f"页面重定向到登录页或404 | work_id={work_id}")
                return []
        except Exception as e:
            crawler_logger.warning(f"检查页面状态失败: {e}")
            return []

        comments = []

        # 调试：保存第一个作品的页面HTML
        if work_id and not hasattr(self, '_debug_saved'):
            try:
                html_content = page.content()
                debug_path = f'debug_page_{work_id}.html'
                with open(debug_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                crawler_logger.info(f"[DEBUG] 页面HTML已保存: {debug_path}")
                self._debug_saved = True
            except Exception as e:
                crawler_logger.warning(f"[DEBUG] 保存HTML失败: {e}")

        # 尝试点击展开评论区
        try:
            expand_btn = page.query_selector('[class*="expand"], [class*="showMore"], button:has-text("评论")')
            if expand_btn:
                expand_btn.click()
                time.sleep(2)
                crawler_logger.debug("点击展开评论区")
        except:
            pass

        scroll_times = 0
        max_scrolls = 10
        last_count = 0

        crawler_logger.debug(f"开始解析评论 | 最大滚动: {max_scrolls} | 每作品最大评论: {self.comments_per_work}")

        # 更新后的选择器列表（适配新版小红书页面）
        selectors = [
            # 2024-2025 新版选择器 - note-text是主要选择器
            '.note-text',
            '.note-text span',
            '.note-comment .content',
            '.note-comment [class*="content"]',
            '[class*="CommentItem"] [class*="content"]',
            '[class*="comment-item"] [class*="note-text"]',
            '[class*="CommentContent"]',
            '[class*="comment-content"]',
            # 通用选择器
            '.comments-container [class*="content"]',
            '[class*="commentList"] [class*="content"]',
            '.comment-item [class*="content"]',
            '[class*="parent-comment"] [class*="content"]',
            # 更多备选
            '[class*="Comment"] [class*="text"]',
            '[class*="comment"] [class*="note-content"]',
        ]

        while len(comments) < self.comments_per_work and scroll_times < max_scrolls:
            comment_elements = []

            # 尝试所有选择器
            try:
                for selector in selectors:
                    try:
                        elements = page.query_selector_all(selector)
                        if elements:
                            comment_elements.extend(elements)
                            if elements:
                                crawler_logger.debug(f"选择器 '{selector}' 找到 {len(elements)} 个元素")
                    except:
                        continue
            except Exception as e:
                crawler_logger.warning(f"查询元素时发生错误(可能页面已导航): {e}")
                break

            # 如果选择器都没找到，尝试通过JS直接获取
            if not comment_elements:
                try:
                    js_elements = page.evaluate('''() => {
                        let results = [];
                        // 方法1: 优先查找note-text元素（小红书新版评论区）
                        let noteTexts = document.querySelectorAll('.note-text');
                        noteTexts.forEach(el => {
                            let text = el.innerText || '';
                            if (text.length > 2 && text.length < 500) {
                                results.push(text.trim());
                            }
                        });
                        // 方法2: 查找包含comment的class
                        if (results.length === 0) {
                            let allDivs = document.querySelectorAll('div, span, p');
                            allDivs.forEach(div => {
                                let className = div.className || '';
                                if (typeof className === 'string' &&
                                    (className.includes('comment') || className.includes('Comment')) &&
                                    !className.includes('container') &&
                                    !className.includes('wrapper') &&
                                    !className.includes('list')) {
                                    let text = div.innerText || '';
                                    if (text.length > 5 && text.length < 500) {
                                        results.push(text.trim());
                                    }
                                }
                            });
                        }
                        // 方法3: 查找评论区常见结构
                        if (results.length === 0) {
                            let noteContent = document.querySelectorAll('[class*="note"]');
                            noteContent.forEach(el => {
                                let text = el.innerText || '';
                                if (text.length > 10 && text.length < 500) {
                                    results.push(text.trim());
                                }
                            });
                        }
                        return results;
                    }''')
                    if js_elements:
                        crawler_logger.debug(f"JS扫描找到 {len(js_elements)} 个可能元素")
                        for text in js_elements:
                            if text and len(text) > 5 and text not in [c['content'] for c in comments]:
                                skip_keywords = ['回复 @', '查看更多', '展开', '收起', '条评论', '小时前', '天前', '分钟前']
                                if not any(kw in text for kw in skip_keywords):
                                    comments.append({
                                        'content': text,
                                        'work_id': work_id
                                    })
                except Exception as e:
                    crawler_logger.debug(f"JS扫描失败: {e}")

            new_comments = 0
            for elem in comment_elements:
                try:
                    content = elem.inner_text().strip()
                    if content and len(content) > 5 and content not in [c['content'] for c in comments]:
                        # 过滤掉明显的非评论内容
                        skip_keywords = ['回复 @', '查看更多', '展开', '收起', '条评论', '小时前', '天前', '分钟前']
                        if not any(kw in content for kw in skip_keywords):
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

                # 如果搜索结果为空，可能是Cookie失效，尝试交互式登录
                if total_works == 0:
                    crawler_logger.warning(f"搜索结果为空，可能需要登录")

                    # 关闭当前浏览器
                    browser.close()

                    # 启动可见模式浏览器等待用户登录
                    crawler_logger.info("启动可见浏览器窗口，等待用户登录...")
                    print("\n" + "=" * 60)
                    print("【需要登录】请在弹出的浏览器窗口中扫码登录")
                    print("【等待时间】60秒内完成登录")
                    print("=" * 60 + "\n")

                    browser, context, page = self._setup_browser(p, force_visible=True)

                    # 导航到首页
                    try:
                        page.goto("https://www.xiaohongshu.com", wait_until='domcontentloaded', timeout=30000)
                    except:
                        pass

                    # 等待用户登录（60秒）
                    login_success = self._wait_for_user_login(browser, context, page, timeout=60)

                    if not login_success:
                        crawler_logger.error("用户未在指定时间内完成登录")
                        return []

                    # 登录成功，重新搜索
                    crawler_logger.info("登录成功，重新搜索...")
                    if progress_callback:
                        progress_callback(0, self.max_works, f"重新搜索... {keyword}")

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
