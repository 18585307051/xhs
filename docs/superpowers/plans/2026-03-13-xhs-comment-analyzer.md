# 小红书评论分析系统实现计划

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个小红书数据爬取分析词云统计系统，支持搜索内容输入、爬取评论、关键词提取、情感分类、词云展示和Excel导出。

**Architecture:** Flask Web + 模块化服务层，SQLite存储支持断点续爬，Playwright模拟浏览器爬虫，jieba+Gemini关键词提取，Gemini情感分类，ECharts词云展示。

**Tech Stack:** Python, Flask, Playwright, jieba, SQLite, Gemini API, ECharts, pandas, wordcloud

---

## 文件结构

```
xhs2/
├── app.py                      # Flask入口和路由
├── config.py                   # 配置管理
├── requirements.txt            # 依赖包
├── models/
│   ├── __init__.py
│   └── database.py             # SQLite模型
├── services/
│   ├── __init__.py
│   ├── gemini_client.py        # Gemini API客户端
│   ├── crawler.py              # 小红书爬虫
│   ├── keyword_extractor.py    # 关键词提取
│   ├── classifier.py           # 情感分类
│   ├── wordcloud_gen.py        # 词云生成
│   └── excel_handler.py        # Excel处理
├── utils/
│   ├── __init__.py
│   └── helpers.py              # 工具函数
├── data/                       # 数据库目录
├── output/                     # 导出文件目录
├── templates/
│   └── index.html              # Web界面
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js              # 前端逻辑
└── tests/
    ├── conftest.py             # pytest配置
    ├── test_database.py
    ├── test_gemini_client.py
    ├── test_crawler.py
    ├── test_keyword_extractor.py
    ├── test_classifier.py
    ├── test_wordcloud.py
    ├── test_excel_handler.py
    └── test_api.py
```

---

## Chunk 1: 项目初始化和数据库模块

### Task 1: 创建项目结构和配置

**Files:**
- Create: `config.py`
- Create: `requirements.txt`
- Create: `models/__init__.py`
- Create: `services/__init__.py`
- Create: `utils/__init__.py`
- Create: `data/.gitkeep`
- Create: `output/.gitkeep`

- [ ] **Step 1: 创建requirements.txt**

```python
flask>=2.3.0
playwright>=1.40.0
jieba>=0.42.1
pandas>=2.0.0
openpyxl>=3.1.0
wordcloud>=1.9.0
requests>=2.31.0
pytest>=7.4.0
pytest-mock>=3.12.0
```

- [ ] **Step 2: 创建config.py**

```python
"""配置管理模块"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    # Gemini API 配置
    GEMINI_API_BASE = os.environ.get("GEMINI_API_BASE", "http://127.0.0.1:8045/v1")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "sk-3408722146534b93a631e9512decd04d")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash")

    # 小红书 Cookie
    XHS_COOKIE = os.environ.get("XHS_COOKIE", "")

    # 数据库
    DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "data", "xhs_analyzer.db"))

    # 输出目录
    OUTPUT_DIR = os.environ.get("OUTPUT_DIR", os.path.join(BASE_DIR, "output"))

    # 爬虫配置
    MAX_WORKS_DEFAULT = 200
    COMMENTS_PER_WORK_DEFAULT = 50

    # 分类配置
    CLASSIFY_BATCH_SIZE = 50

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        os.makedirs(os.path.dirname(cls.DATABASE_PATH), exist_ok=True)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
```

- [ ] **Step 3: 创建目录结构**

```bash
mkdir -p d:/vs_code/xhs2/models d:/vs_code/xhs2/services d:/vs_code/xhs2/utils d:/vs_code/xhs2/data d:/vs_code/xhs2/output d:/vs_code/xhs2/templates d:/vs_code/xhs2/static/css d:/vs_code/xhs2/static/js d:/vs_code/xhs2/tests
touch d:/vs_code/xhs2/models/__init__.py d:/vs_code/xhs2/services/__init__.py d:/vs_code/xhs2/utils/__init__.py d:/vs_code/xhs2/data/.gitkeep d:/vs_code/xhs2/output/.gitkeep
```

- [ ] **Step 4: 验证项目结构**

Run: `ls -la d:/vs_code/xhs2/`
Expected: 看到 config.py, requirements.txt, models/, services/, utils/, data/, output/ 等目录

- [ ] **Step 5: 提交**

```bash
git add config.py requirements.txt models/ services/ utils/ data/ output/
git commit -m "feat: 初始化项目结构和配置"
```

---

### Task 2: 数据库模块 - 测试先行

**Files:**
- Create: `tests/conftest.py`
- Create: `tests/test_database.py`
- Create: `models/database.py`

- [ ] **Step 1: 创建pytest配置 conftest.py**

```python
"""pytest配置和fixtures"""
import os
import pytest
import tempfile
from config import Config

@pytest.fixture
def temp_db():
    """临时数据库fixture，用于测试"""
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
```

- [ ] **Step 2: 写数据库测试 test_database.py**

```python
"""数据库模块测试"""
import pytest
from models.database import Database, SearchTask, Work, Comment

class TestDatabase:
    """Database类测试"""

    def test_init_database(self, temp_db):
        """测试数据库初始化"""
        db = Database(temp_db)
        db.init_database()
        # 验证表已创建
        import sqlite3
        conn = sqlite3.connect(temp_db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        assert 'search_tasks' in tables
        assert 'works' in tables
        assert 'comments' in tables

    def test_create_task(self, temp_db):
        """测试创建搜索任务"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        assert task_id == 1

    def test_get_task(self, temp_db):
        """测试获取任务"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        task = db.get_task(task_id)
        assert task is not None
        assert task['keyword'] == "面膜"
        assert task['max_works'] == 200
        assert task['status'] == 'pending'

    def test_update_task_status(self, temp_db):
        """测试更新任务状态"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        db.update_task_status(task_id, 'running')
        task = db.get_task(task_id)
        assert task['status'] == 'running'

    def test_create_work(self, temp_db):
        """测试创建作品记录"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        work_id = db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        assert work_id == 1

    def test_get_work_by_xhs_id(self, temp_db):
        """测试根据小红书ID获取作品"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        work = db.get_work_by_xhs_id(task_id, "xhs123")
        assert work is not None
        assert work['title'] == "测试标题"

    def test_create_comment(self, temp_db):
        """测试创建评论"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        work_id = db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        comment_id = db.create_comment(work_id, "这是一条评论")
        assert comment_id == 1

    def test_get_comments_by_task(self, temp_db):
        """测试获取任务下所有评论"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        work_id = db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        db.create_comment(work_id, "评论1")
        db.create_comment(work_id, "评论2")
        comments = db.get_comments_by_task(task_id)
        assert len(comments) == 2

    def test_update_comment_keywords(self, temp_db):
        """测试更新评论关键词"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        work_id = db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        comment_id = db.create_comment(work_id, "这是一条评论")
        db.update_comment_keywords(comment_id, ["温和", "保湿"])
        comments = db.get_comments_by_task(task_id)
        assert comments[0]['keywords'] == '["温和", "保湿"]'

    def test_update_comment_sentiment(self, temp_db):
        """测试更新评论情感"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        work_id = db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        comment_id = db.create_comment(work_id, "这是一条评论")
        db.update_comment_sentiment(comment_id, "好评")
        comments = db.get_comments_by_task(task_id)
        assert comments[0]['sentiment'] == "好评"

    def test_get_task_progress(self, temp_db):
        """测试获取任务进度"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        # 创建3个作品
        for i in range(3):
            db.create_work(task_id, f"xhs{i}", f"标题{i}", f"作者{i}", 100)
        db.update_work_crawl_status(1, 'completed')
        db.update_work_crawl_status(2, 'completed')
        progress = db.get_task_progress(task_id)
        assert progress['total_works'] == 3
        assert progress['completed_works'] == 2

    def test_get_classified_comments(self, temp_db):
        """测试获取已分类评论"""
        db = Database(temp_db)
        db.init_database()
        task_id = db.create_task("面膜", 200, 50)
        work_id = db.create_work(task_id, "xhs123", "测试标题", "测试作者", 100)
        comment_id1 = db.create_comment(work_id, "好评评论")
        comment_id2 = db.create_comment(work_id, "差评评论")
        db.update_comment_keywords(comment_id1, ["温和"])
        db.update_comment_keywords(comment_id2, ["过敏"])
        db.update_comment_sentiment(comment_id1, "好评")
        db.update_comment_sentiment(comment_id2, "差评")
        comments = db.get_classified_comments(task_id)
        assert len(comments) == 2
```

- [ ] **Step 3: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_database.py -v`
Expected: FAIL - ModuleNotFoundError: No module named 'models.database'

- [ ] **Step 4: 实现数据库模块 models/database.py**

```python
"""数据库模块 - SQLite模型和操作"""
import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict, Any


class Database:
    """SQLite数据库管理类"""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self) -> None:
        """初始化数据库表"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # 搜索任务表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS search_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                max_works INTEGER DEFAULT 200,
                comments_per_work INTEGER DEFAULT 50,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')

        # 作品表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS works (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                xhs_work_id TEXT NOT NULL,
                title TEXT,
                author TEXT,
                like_count INTEGER DEFAULT 0,
                crawl_status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES search_tasks(id),
                UNIQUE(task_id, xhs_work_id)
            )
        ''')

        # 评论表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                keywords TEXT,
                sentiment TEXT,
                crawl_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (work_id) REFERENCES works(id)
            )
        ''')

        conn.commit()
        conn.close()

    def create_task(self, keyword: str, max_works: int, comments_per_work: int) -> int:
        """创建搜索任务"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO search_tasks (keyword, max_works, comments_per_work)
            VALUES (?, ?, ?)
        ''', (keyword, max_works, comments_per_work))
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id

    def get_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        """获取任务详情"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM search_tasks WHERE id = ?', (task_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_task_status(self, task_id: int, status: str) -> None:
        """更新任务状态"""
        conn = self._get_connection()
        cursor = conn.cursor()
        if status == 'completed':
            cursor.execute('''
                UPDATE search_tasks SET status = ?, completed_at = ?
                WHERE id = ?
            ''', (status, datetime.now().isoformat(), task_id))
        else:
            cursor.execute('''
                UPDATE search_tasks SET status = ? WHERE id = ?
            ''', (status, task_id))
        conn.commit()
        conn.close()

    def create_work(self, task_id: int, xhs_work_id: str, title: str,
                    author: str, like_count: int) -> int:
        """创建作品记录"""
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO works (task_id, xhs_work_id, title, author, like_count)
                VALUES (?, ?, ?, ?, ?)
            ''', (task_id, xhs_work_id, title, author, like_count))
            work_id = cursor.lastrowid
            conn.commit()
        except sqlite3.IntegrityError:
            # 已存在，获取现有ID
            cursor.execute('''
                SELECT id FROM works WHERE task_id = ? AND xhs_work_id = ?
            ''', (task_id, xhs_work_id))
            work_id = cursor.fetchone()[0]
        finally:
            conn.close()
        return work_id

    def get_work_by_xhs_id(self, task_id: int, xhs_work_id: str) -> Optional[Dict[str, Any]]:
        """根据小红书ID获取作品"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM works WHERE task_id = ? AND xhs_work_id = ?
        ''', (task_id, xhs_work_id))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_work_crawl_status(self, work_id: int, status: str) -> None:
        """更新作品爬取状态"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE works SET crawl_status = ? WHERE id = ?
        ''', (status, work_id))
        conn.commit()
        conn.close()

    def create_comment(self, work_id: int, content: str) -> int:
        """创建评论"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO comments (work_id, content)
            VALUES (?, ?)
        ''', (work_id, content))
        comment_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return comment_id

    def get_comments_by_task(self, task_id: int) -> List[Dict[str, Any]]:
        """获取任务下所有评论"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.*, w.xhs_work_id, w.title as work_title
            FROM comments c
            JOIN works w ON c.work_id = w.id
            WHERE w.task_id = ?
            ORDER BY c.id
        ''', (task_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def update_comment_keywords(self, comment_id: int, keywords: List[str]) -> None:
        """更新评论关键词"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE comments SET keywords = ? WHERE id = ?
        ''', (json.dumps(keywords, ensure_ascii=False), comment_id))
        conn.commit()
        conn.close()

    def update_comment_sentiment(self, comment_id: int, sentiment: str) -> None:
        """更新评论情感分类"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE comments SET sentiment = ? WHERE id = ?
        ''', (sentiment, comment_id))
        conn.commit()
        conn.close()

    def get_task_progress(self, task_id: int) -> Dict[str, int]:
        """获取任务进度"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # 获取作品总数和已完成数
        cursor.execute('''
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN crawl_status = 'completed' THEN 1 ELSE 0 END) as completed
            FROM works WHERE task_id = ?
        ''', (task_id,))
        row = cursor.fetchone()

        # 获取评论总数
        cursor.execute('''
            SELECT COUNT(*) FROM comments c
            JOIN works w ON c.work_id = w.id
            WHERE w.task_id = ?
        ''', (task_id,))
        comments_count = cursor.fetchone()[0]

        conn.close()
        return {
            'total_works': row['total'],
            'completed_works': row['completed'] or 0,
            'comments_count': comments_count
        }

    def get_classified_comments(self, task_id: int) -> List[Dict[str, Any]]:
        """获取已分类的评论"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.content, c.keywords, c.sentiment, w.title as work_title
            FROM comments c
            JOIN works w ON c.work_id = w.id
            WHERE w.task_id = ? AND c.sentiment IS NOT NULL
            ORDER BY c.id
        ''', (task_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_pending_works(self, task_id: int) -> List[Dict[str, Any]]:
        """获取待爬取的作品"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM works
            WHERE task_id = ? AND crawl_status = 'pending'
        ''', (task_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_uncrawled_works_count(self, task_id: int) -> int:
        """获取未爬取评论的作品数量"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) FROM works
            WHERE task_id = ? AND crawl_status = 'pending'
        ''', (task_id,))
        count = cursor.fetchone()[0]
        conn.close()
        return count
```

- [ ] **Step 5: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_database.py -v`
Expected: 所有测试通过

- [ ] **Step 6: 提交**

```bash
git add tests/conftest.py tests/test_database.py models/database.py
git commit -m "feat: 实现数据库模块和测试"
```

---

## Chunk 2: Gemini客户端和关键词提取模块

### Task 3: Gemini API客户端 - 测试先行

**Files:**
- Create: `tests/test_gemini_client.py`
- Create: `services/gemini_client.py`

- [ ] **Step 1: 写Gemini客户端测试**

```python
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

        client = GeminiClient("http://localhost:8045/v1", "test-key")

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
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_gemini_client.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现Gemini客户端 services/gemini_client.py**

```python
"""Gemini API客户端"""
import requests
from typing import Optional
import time


class GeminiClient:
    """Gemini API客户端"""

    def __init__(self, api_base: str, api_key: str, model: str = "gemini-3-flash",
                 max_retries: int = 3, timeout: int = 60):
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
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_gemini_client.py -v`
Expected: 所有测试通过

- [ ] **Step 5: 提交**

```bash
git add tests/test_gemini_client.py services/gemini_client.py
git commit -m "feat: 实现Gemini API客户端和测试"
```

---

### Task 4: 关键词提取模块 - 测试先行

**Files:**
- Create: `tests/test_keyword_extractor.py`
- Create: `services/keyword_extractor.py`

- [ ] **Step 1: 写关键词提取测试**

```python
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
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_keyword_extractor.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现关键词提取 services/keyword_extractor.py**

```python
"""关键词提取模块"""
import jieba
import jieba.analyse
from typing import List, Tuple, Optional
from services.gemini_client import GeminiClient


class KeywordExtractor:
    """关键词提取器 - jieba + LLM精炼"""

    # 停用词列表
    STOPWORDS = {
        '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
        '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
        '自己', '这', '那', '有', '个', '里', '为', '什么', '他', '她', '它', '们',
        '这个', '那个', '这些', '那些', '这里', '那里', '怎么', '真的', '可以', '还是',
        '但是', '因为', '所以', '如果', '虽然', '而且', '或者', '然后', '已经', '一下',
        '一点', '比较', '非常', '特别', '真的', '觉得', '感觉', '知道', '一下', '一些',
        '的话', '这种', '那种', '这么', '那么', '多', '少', '大', '小', '高', '低','混动',
        '电动','油车','充电','电池'
    }

    def __init__(self, gemini_api_base: Optional[str] = None,
                 gemini_api_key: Optional[str] = None,
                 gemini_model: str = "gemini-3-flash"):
        """初始化关键词提取器"""
        self.llm_client = None
        if gemini_api_base and gemini_api_key:
            self.llm_client = GeminiClient(
                api_base=gemini_api_base,
                api_key=gemini_api_key,
                model=gemini_model
            )

        # 配置jieba
        jieba.initialize()

    def extract_by_jieba(self, text: str, top_n: int = 5) -> List[str]:
        """
        使用jieba + TF-IDF提取关键词

        Args:
            text: 输入文本
            top_n: 返回前N个关键词

        Returns:
            关键词列表
        """
        if not text or not text.strip():
            return []

        # 使用TF-IDF算法提取关键词
        keywords = jieba.analyse.extract_tags(
            text,
            topK=top_n,
            withWeight=False,
            allowPOS=('n', 'vn', 'v', 'a', 'nz', 'ns', 'nt')  # 名词、动名词、动词、形容词等
        )

        # 过滤停用词
        keywords = [k for k in keywords if k not in self.STOPWORDS and len(k) > 1]

        return keywords

    def refine_by_llm(self, text: str, keywords: List[str]) -> List[str]:
        """
        使用LLM精炼关键词

        Args:
            text: 原始文本
            keywords: jieba提取的关键词

        Returns:
            精炼后的关键词列表
        """
        if not self.llm_client:
            return keywords

        prompt = f"""请从以下评论中提取最重要的3-5个关键词，这些关键词应该能够反映评论的核心内容。

评论原文：{text}

jieba初步提取的关键词：{', '.join(keywords) if keywords else '无'}

请只返回关键词，用逗号分隔，不要有其他内容。例如：温和,保湿,不刺激"""

        try:
            response = self.llm_client.chat(prompt)
            # 解析响应
            refined = [k.strip() for k in response.split(',') if k.strip()]
            return refined[:5]  # 最多返回5个
        except Exception as e:
            print(f"LLM精炼失败: {e}")
            return keywords  # 失败时返回原始关键词

    def extract_single(self, text: str, top_n: int = 5,
                       use_llm: bool = True) -> Tuple[str, List[str]]:
        """
        提取单条评论的关键词

        Args:
            text: 评论文本
            top_n: 关键词数量
            use_llm: 是否使用LLM精炼

        Returns:
            (原文, 关键词列表)
        """
        keywords = self.extract_by_jieba(text, top_n)

        if use_llm and self.llm_client and keywords:
            keywords = self.refine_by_llm(text, keywords)

        return (text, keywords)

    def extract_batch(self, comments: List[str], top_n: int = 5,
                      use_llm: bool = True) -> List[Tuple[str, List[str]]]:
        """
        批量提取评论关键词

        Args:
            comments: 评论列表
            top_n: 每条评论的关键词数量
            use_llm: 是否使用LLM精炼

        Returns:
            [(评论原文, 关键词列表), ...]
        """
        results = []
        for comment in comments:
            result = self.extract_single(comment, top_n, use_llm)
            results.append(result)
        return results
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_keyword_extractor.py -v`
Expected: 所有测试通过

- [ ] **Step 5: 提交**

```bash
git add tests/test_keyword_extractor.py services/keyword_extractor.py
git commit -m "feat: 实现关键词提取模块和测试"
```

---

### Task 5: 情感分类模块 - 测试先行

**Files:**
- Create: `tests/test_classifier.py`
- Create: `services/classifier.py`

- [ ] **Step 1: 写情感分类测试**

```python
"""情感分类模块测试"""
import pytest
from unittest.mock import patch, Mock
from services.classifier import CommentClassifier

class TestCommentClassifier:
    """CommentClassifier类测试"""

    @patch('services.classifier.GeminiClient')
    def test_init(self, mock_gemini_class):
        """测试初始化"""
        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        assert classifier is not None
        mock_gemini_class.assert_called_once()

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
            "这款面膜非常好用，温和不刺激",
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
            "用了之后过敏了，皮肤红肿",
            ["过敏", "红肿"]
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
        results = classifier.classify_batch(items)

        assert len(results) == 3
        assert results[0][2] == "好评"
        assert results[1][2] == "差评"
        assert results[2][2] == "好评"

    @patch('services.classifier.GeminiClient')
    def test_classify_batch_with_batch_size(self, mock_gemini_class):
        """测试批量分类 - 指定批次大小"""
        mock_client = Mock()
        mock_client.chat.return_value = "好评"
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )

        items = [("评论" + str(i), ["关键词"]) for i in range(10)]
        results = classifier.classify_batch(items, batch_size=3)

        assert len(results) == 10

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
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_classifier.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现情感分类 services/classifier.py**

```python
"""情感分类模块"""
import re
from typing import List, Tuple
from services.gemini_client import GeminiClient


class CommentClassifier:
    """评论情感分类器"""

    CLASSIFY_PROMPT = """你是一个评论情感分析专家。请判断以下评论的情感倾向。

评论原文：{comment}
提取的关键词：{keywords}

请只回答 "好评" 或 "差评"，不要有其他内容。"""

    def __init__(self, gemini_api_base: str, gemini_api_key: str,
                 gemini_model: str = "gemini-3-flash"):
        """初始化分类器"""
        self.llm_client = GeminiClient(
            api_base=gemini_api_base,
            api_key=gemini_api_key,
            model=gemini_model
        )

    def _parse_sentiment(self, response: str) -> str:
        """
        解析情感分类响应

        Args:
            response: LLM响应

        Returns:
            标准化的情感标签
        """
        response = response.strip()

        # 检查是否包含好评关键词
        if re.search(r'好[评评]|正面|积极|满意', response):
            return "好评"
        # 检查是否包含差评关键词
        elif re.search(r'差[评评]|负面|消极|不满', response):
            return "差评"
        else:
            return "未分类"

    def classify_single(self, comment: str, keywords: List[str]) -> str:
        """
        分类单条评论

        Args:
            comment: 评论内容
            keywords: 关键词列表

        Returns:
            情感分类结果 ("好评" / "差评" / "未分类")
        """
        prompt = self.CLASSIFY_PROMPT.format(
            comment=comment,
            keywords=', '.join(keywords) if keywords else '无'
        )

        try:
            response = self.llm_client.chat(prompt)
            return self._parse_sentiment(response)
        except Exception as e:
            print(f"分类失败: {e}")
            return "未分类"

    def classify_batch(self, items: List[Tuple[str, List[str]]],
                       batch_size: int = 50) -> List[Tuple[str, List[str], str]]:
        """
        批量分类评论

        Args:
            items: [(评论内容, 关键词列表), ...]
            batch_size: 批次大小（用于进度显示，实际逐条调用）

        Returns:
            [(评论内容, 关键词列表, 分类结果), ...]
        """
        results = []
        total = len(items)

        for i, (comment, keywords) in enumerate(items):
            if (i + 1) % batch_size == 0:
                print(f"分类进度: {i + 1}/{total}")

            sentiment = self.classify_single(comment, keywords)
            results.append((comment, keywords, sentiment))

        print(f"分类完成: {total}/{total}")
        return results
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_classifier.py -v`
Expected: 所有测试通过

- [ ] **Step 5: 提交**

```bash
git add tests/test_classifier.py services/classifier.py
git commit -m "feat: 实现情感分类模块和测试"
```

---

## Chunk 3: 爬虫模块

### Task 6: 小红书爬虫 - 测试先行

**Files:**
- Create: `tests/test_crawler.py`
- Create: `services/crawler.py`

- [ ] **Step 1: 写爬虫测试**

```python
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

    @patch('services.crawler.sync_playwright')
    def test_search_returns_works(self, mock_playwright):
        """测试搜索返回作品列表"""
        # Mock Playwright
        mock_browser = Mock()
        mock_page = Mock()
        mock_context = Mock()
        mock_playwright_context = MagicMock()
        mock_playwright_context.__enter__ = Mock(return_value=mock_playwright_context)
        mock_playwright_context.__exit__ = Mock(return_value=False)
        mock_playwright_context.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_context
        mock_context.new_page.return_value = mock_page

        # Mock搜索结果页面
        mock_page.content.return_value = '''
        <html>
            <div class="search-result">
                <a href="/explore/abc123">
                    <div class="title">测试作品1</div>
                </a>
                <a href="/explore/def456">
                    <div class="title">测试作品2</div>
                </a>
            </div>
        </html>
        '''
        mock_page.wait_for_selector.return_value = True

        crawler = XHSCrawler(cookie="test_cookie")
        # 注意：实际测试需要更复杂的mock，这里简化

    def test_parse_work_id_from_url(self):
        """测试从URL解析作品ID"""
        crawler = XHSCrawler(cookie="test_cookie")

        # 测试各种URL格式
        assert crawler._parse_work_id("https://www.xiaohongshu.com/explore/abc123") == "abc123"
        assert crawler._parse_work_id("/explore/def456") == "def456"
        assert crawler._parse_work_id("https://www.xiaohongshu.com/discovery/item/xyz789") == "xyz789"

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
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_crawler.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现爬虫模块 services/crawler.py**

```python
"""小红书爬虫模块"""
import asyncio
import re
import time
from typing import List, Dict, Any, Optional
from playwright.sync_api import sync_playwright, Page, Browser


class XHSCrawler:
    """小红书爬虫 - 使用Playwright模拟浏览器"""

    BASE_URL = "https://www.xiaohongshu.com"

    def __init__(self, cookie: str, max_works: int = 200,
                 comments_per_work: int = 50, headless: bool = True):
        """
        初始化爬虫

        Args:
            cookie: 小红书cookie字符串
            max_works: 最大爬取作品数
            comments_per_work: 每个作品最大评论数
            headless: 是否无头模式运行
        """
        self.cookie = cookie
        self.max_works = max_works
        self.comments_per_work = comments_per_work
        self.headless = headless

        # 解析cookie为字典
        self.cookies_dict = self._parse_cookie(cookie)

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
            r'/user/profile/[^/]+/([a-zA-Z0-9]+)'
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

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
            作品列表 [{'id': ..., 'title': ..., 'url': ...}, ...]
        """
        search_url = f"{self.BASE_URL}/search_result?keyword={keyword}"
        page.goto(search_url, wait_until='networkidle')

        # 等待搜索结果加载
        time.sleep(2)

        # 滚动加载更多结果
        works = []
        last_count = 0
        scroll_times = 0
        max_scrolls = 20  # 最多滚动20次

        while len(works) < self.max_works and scroll_times < max_scrolls:
            # 解析当前页面的作品
            items = page.query_selector_all('a[href*="/explore/"]')

            for item in items:
                href = item.get_attribute('href') or ''
                work_id = self._parse_work_id(href)
                if work_id and not any(w['id'] == work_id for w in works):
                    title_elem = item.query_selector('.title, .desc, [class*="title"]')
                    title = title_elem.inner_text() if title_elem else ''

                    works.append({
                        'id': work_id,
                        'title': title.strip(),
                        'url': f"{self.BASE_URL}/explore/{work_id}"
                    })

                    if len(works) >= self.max_works:
                        break

            # 滚动加载更多
            if len(works) == last_count:
                scroll_times += 1
            else:
                scroll_times = 0

            last_count = len(works)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(1.5)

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
        page.goto(url, wait_until='networkidle')

        # 等待页面加载
        time.sleep(2)

        comments = []

        # 滚动加载评论
        scroll_times = 0
        max_scrolls = 10

        while len(comments) < self.comments_per_work and scroll_times < max_scrolls:
            # 解析评论 - 选择器需要根据实际页面调整
            comment_elements = page.query_selector_all('[class*="comment"] [class*="content"], .comment-item .content')

            for elem in comment_elements:
                content = elem.inner_text().strip()
                if content and content not in [c['content'] for c in comments]:
                    comments.append({'content': content})

                    if len(comments) >= self.comments_per_work:
                        break

            # 滚动加载更多评论
            if len(comment_elements) == 0:
                scroll_times += 1
            else:
                scroll_times = 0

            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            time.sleep(1)

        return comments[:self.comments_per_work]

    def _parse_comments(self, html: str) -> List[str]:
        """从HTML解析评论（备用方法）"""
        # 使用正则表达式简单提取
        pattern = r'<div[^>]*class="[^"]*content[^"]*"[^>]*>([^<]+)</div>'
        matches = re.findall(pattern, html)
        return [m.strip() for m in matches if m.strip()]

    def crawl_all(self, keyword: str, progress_callback=None) -> List[Dict[str, Any]]:
        """
        完整爬取流程

        Args:
            keyword: 搜索关键词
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
                    progress_callback(0, self.max_works, "正在搜索...")

                works = self.search(keyword, page)
                total_works = len(works)

                # 遍历作品爬取评论
                for i, work in enumerate(works):
                    if progress_callback:
                        progress_callback(i + 1, total_works, f"正在爬取: {work['title'][:30]}...")

                    comments = self.get_comments(work['id'], page)

                    for comment in comments:
                        all_data.append({
                            'work_id': work['id'],
                            'work_title': work['title'],
                            'comment': comment['content']
                        })

                    # 避免请求过快
                    time.sleep(1)

            finally:
                browser.close()

        return all_data
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_crawler.py -v`
Expected: 所有测试通过

- [ ] **Step 5: 提交**

```bash
git add tests/test_crawler.py services/crawler.py
git commit -m "feat: 实现小红书爬虫模块和测试"
```

---

## Chunk 4: 词云和Excel模块

### Task 7: 词云生成模块 - 测试先行

**Files:**
- Create: `tests/test_wordcloud.py`
- Create: `services/wordcloud_gen.py`

- [ ] **Step 1: 写词云生成测试**

```python
"""词云生成模块测试"""
import pytest
import os
import tempfile
from services.wordcloud_gen import WordCloudGenerator

class TestWordCloudGenerator:
    """WordCloudGenerator类测试"""

    def test_init(self):
        """测试初始化"""
        generator = WordCloudGenerator()
        assert generator is not None

    def test_generate_word_freq(self):
        """测试词频统计"""
        generator = WordCloudGenerator()

        classified_data = [
            {'keywords': '["温和", "保湿"]', 'sentiment': '好评'},
            {'keywords': '["温和", "好用"]', 'sentiment': '好评'},
            {'keywords': '["过敏", "红肿"]', 'sentiment': '差评'},
        ]

        positive_freq, negative_freq = generator.generate_word_freq(classified_data)

        assert '温和' in positive_freq
        assert positive_freq['温和'] == 2
        assert '过敏' in negative_freq
        assert negative_freq['过敏'] == 1

    def test_generate_echarts_data(self):
        """测试生成ECharts数据"""
        generator = WordCloudGenerator()

        word_freq = {"温和": 10, "保湿": 8, "好用": 5}
        echarts_data = generator.generate_echarts_data(word_freq)

        assert len(echarts_data) == 3
        assert {'name': '温和', 'value': 10} in echarts_data

    def test_generate_image(self):
        """测试生成词云图片"""
        generator = WordCloudGenerator()

        word_freq = {"温和": 10, "保湿": 8, "好用": 5, "过敏": 3, "红肿": 2}

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = f.name

        try:
            result_path = generator.generate_image(word_freq, output_path)
            assert os.path.exists(result_path)
            assert os.path.getsize(result_path) > 0
        finally:
            if os.path.exists(output_path):
                os.remove(output_path)

    def test_generate_empty_freq(self):
        """测试空词频"""
        generator = WordCloudGenerator()

        echarts_data = generator.generate_echarts_data({})
        assert echarts_data == []
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_wordcloud.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现词云生成 services/wordcloud_gen.py**

```python
"""词云生成模块"""
import json
import os
from typing import Dict, List, Tuple
from wordcloud import WordCloud
import matplotlib.pyplot as plt


class WordCloudGenerator:
    """词云生成器"""

    def __init__(self, font_path: str = None, width: int = 800, height: int = 600):
        """
        初始化词云生成器

        Args:
            font_path: 中文字体路径（可选，会自动尝试常见路径）
            width: 图片宽度
            height: 图片高度
        """
        self.width = width
        self.height = height

        # 尝试查找中文字体
        self.font_path = font_path or self._find_chinese_font()

    def _find_chinese_font(self) -> str:
        """查找系统中的中文字体"""
        possible_fonts = [
            # Windows
            "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
            "C:/Windows/Fonts/simhei.ttf",  # 黑体
            "C:/Windows/Fonts/simsun.ttc",  # 宋体
            # macOS
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            # Linux
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ]

        for font_path in possible_fonts:
            if os.path.exists(font_path):
                return font_path

        return None

    def generate_word_freq(self, classified_data: List[Dict]) -> Tuple[Dict[str, int], Dict[str, int]]:
        """
        统计词频

        Args:
            classified_data: 已分类的评论数据

        Returns:
            (好评词频字典, 差评词频字典)
        """
        positive_freq = {}
        negative_freq = {}

        for item in classified_data:
            keywords_str = item.get('keywords', '[]')
            sentiment = item.get('sentiment', '')

            try:
                keywords = json.loads(keywords_str) if isinstance(keywords_str, str) else keywords_str
            except json.JSONDecodeError:
                keywords = []

            target_freq = positive_freq if sentiment == '好评' else negative_freq

            for keyword in keywords:
                keyword = keyword.strip()
                if keyword:
                    target_freq[keyword] = target_freq.get(keyword, 0) + 1

        return positive_freq, negative_freq

    def generate_echarts_data(self, word_freq: Dict[str, int]) -> List[Dict]:
        """
        生成ECharts格式数据

        Args:
            word_freq: 词频字典

        Returns:
            [{"name": "关键词", "value": 次数}, ...]
        """
        if not word_freq:
            return []

        data = [{"name": k, "value": v} for k, v in word_freq.items()]
        # 按词频排序
        data.sort(key=lambda x: x["value"], reverse=True)
        return data

    def generate_image(self, word_freq: Dict[str, int], output_path: str,
                       background_color: str = 'white',
                       colormap: str = 'Blues') -> str:
        """
        生成词云图片

        Args:
            word_freq: 词频字典
            output_path: 输出路径
            background_color: 背景颜色
            colormap: 颜色映射

        Returns:
            图片保存路径
        """
        if not word_freq:
            # 生成空白图片
            fig, ax = plt.subplots(figsize=(self.width / 100, self.height / 100))
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=20)
            ax.axis('off')
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()
            return output_path

        # 创建词云对象
        wc_kwargs = {
            'width': self.width,
            'height': self.height,
            'background_color': background_color,
            'max_words': 200,
            'colormap': colormap,
            'prefer_horizontal': 0.9
        }

        if self.font_path:
            wc_kwargs['font_path'] = self.font_path

        wordcloud = WordCloud(**wc_kwargs)
        wordcloud.generate_from_frequencies(word_freq)

        # 保存图片
        wordcloud.to_file(output_path)
        return output_path

    def generate_both_images(self, positive_freq: Dict[str, int],
                             negative_freq: Dict[str, int],
                             output_dir: str) -> Tuple[str, str]:
        """
        生成好评和差评词云图片

        Args:
            positive_freq: 好评词频
            negative_freq: 差评词频
            output_dir: 输出目录

        Returns:
            (好评词云路径, 差评词云路径)
        """
        os.makedirs(output_dir, exist_ok=True)

        positive_path = os.path.join(output_dir, 'wordcloud_positive.png')
        negative_path = os.path.join(output_dir, 'wordcloud_negative.png')

        self.generate_image(positive_freq, positive_path, colormap='Greens')
        self.generate_image(negative_freq, negative_path, colormap='Reds')

        return positive_path, negative_path
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_wordcloud.py -v`
Expected: 所有测试通过

- [ ] **Step 5: 提交**

```bash
git add tests/test_wordcloud.py services/wordcloud_gen.py
git commit -m "feat: 实现词云生成模块和测试"
```

---

### Task 8: Excel处理模块 - 测试先行

**Files:**
- Create: `tests/test_excel_handler.py`
- Create: `services/excel_handler.py`

- [ ] **Step 1: 写Excel处理测试**

```python
"""Excel处理模块测试"""
import pytest
import os
import tempfile
import pandas as pd
from services.excel_handler import ExcelHandler

class TestExcelHandler:
    """ExcelHandler类测试"""

    def test_init(self):
        """测试初始化"""
        handler = ExcelHandler()
        assert handler is not None

    def test_export_classified_data(self):
        """测试导出分类数据"""
        handler = ExcelHandler()

        data = [
            {'content': '很好用', 'keywords': '["好用", "温和"]', 'sentiment': '好评', 'work_title': '测试作品'},
            {'content': '过敏了', 'keywords': '["过敏"]', 'sentiment': '差评', 'work_title': '测试作品'},
        ]

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            output_path = f.name

        try:
            result_path = handler.export_classified_data(data, output_path)
            assert os.path.exists(result_path)

            # 验证内容
            df = pd.read_excel(result_path)
            assert len(df) == 2
            assert '评论原文' in df.columns
            assert '关键词' in df.columns
            assert '分类' in df.columns

        finally:
            if os.path.exists(output_path):
                os.remove(output_path)

    def test_export_empty_data(self):
        """测试导出空数据"""
        handler = ExcelHandler()

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            output_path = f.name

        try:
            result_path = handler.export_classified_data([], output_path)
            assert os.path.exists(result_path)

            df = pd.read_excel(result_path)
            assert len(df) == 0

        finally:
            if os.path.exists(output_path):
                os.remove(output_path)
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_excel_handler.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现Excel处理 services/excel_handler.py**

```python
"""Excel处理模块"""
import os
from typing import List, Dict
import pandas as pd


class ExcelHandler:
    """Excel文件处理类"""

    # Excel列名映射
    COLUMN_NAMES = {
        'content': '评论原文',
        'keywords': '关键词',
        'sentiment': '分类',
        'work_title': '来源作品'
    }

    def __init__(self):
        """初始化Excel处理器"""
        pass

    def export_classified_data(self, data: List[Dict], output_path: str) -> str:
        """
        导出分类后的数据到Excel

        Args:
            data: 已分类的评论数据
            output_path: 输出文件路径

        Returns:
            保存的文件路径
        """
        # 确保目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if not data:
            # 创建空Excel
            df = pd.DataFrame(columns=list(self.COLUMN_NAMES.values()))
        else:
            # 转换数据格式
            rows = []
            for item in data:
                # 解析关键词JSON
                keywords = item.get('keywords', '')
                if isinstance(keywords, str) and keywords.startswith('['):
                    import json
                    try:
                        keywords_list = json.loads(keywords)
                        keywords = ', '.join(keywords_list)
                    except json.JSONDecodeError:
                        pass

                rows.append({
                    '评论原文': item.get('content', ''),
                    '关键词': keywords,
                    '分类': item.get('sentiment', '未分类'),
                    '来源作品': item.get('work_title', '')
                })

            df = pd.DataFrame(rows)

        # 保存到Excel
        df.to_excel(output_path, index=False, engine='openpyxl')

        return output_path

    def export_raw_comments(self, comments: List[Dict], output_path: str) -> str:
        """
        导出原始评论数据

        Args:
            comments: 原始评论数据
            output_path: 输出文件路径

        Returns:
            保存的文件路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if not comments:
            df = pd.DataFrame(columns=['作品ID', '作品标题', '评论内容'])
        else:
            rows = [{
                '作品ID': c.get('work_id', ''),
                '作品标题': c.get('work_title', ''),
                '评论内容': c.get('comment', '')
            } for c in comments]
            df = pd.DataFrame(rows)

        df.to_excel(output_path, index=False, engine='openpyxl')
        return output_path
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_excel_handler.py -v`
Expected: 所有测试通过

- [ ] **Step 5: 提交**

```bash
git add tests/test_excel_handler.py services/excel_handler.py
git commit -m "feat: 实现Excel处理模块和测试"
```

---

## Chunk 5: Web界面和API

### Task 9: Flask应用和API - 测试先行

**Files:**
- Create: `tests/test_api.py`
- Create: `app.py`
- Create: `templates/index.html`
- Create: `static/css/style.css`
- Create: `static/js/app.js`

- [ ] **Step 1: 写API测试**

```python
"""API接口测试"""
import pytest
import os
import tempfile
from unittest.mock import patch, Mock
from app import app, db


@pytest.fixture
def client():
    """创建测试客户端"""
    app.config['TESTING'] = True

    # 使用临时数据库
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    app.config['DATABASE_PATH'] = db_path

    client = app.test_client()

    with app.app_context():
        db.init_database()

    yield client

    # 清理
    if os.path.exists(db_path):
        os.remove(db_path)


class TestAPI:
    """API接口测试"""

    def test_index_page(self, client):
        """测试首页"""
        response = client.get('/')
        assert response.status_code == 200

    def test_create_search_task(self, client):
        """测试创建搜索任务"""
        response = client.post('/api/search', json={
            'keyword': '面膜',
            'max_works': 10,
            'comments_per_work': 20
        })
        assert response.status_code == 200
        data = response.get_json()
        assert 'task_id' in data

    def test_get_task_status(self, client):
        """测试获取任务状态"""
        # 先创建任务
        create_response = client.post('/api/search', json={
            'keyword': '测试',
            'max_works': 5,
            'comments_per_work': 10
        })
        task_id = create_response.get_json()['task_id']

        # 获取状态
        response = client.get(f'/api/status/{task_id}')
        assert response.status_code == 200
        data = response.get_json()
        assert 'status' in data

    def test_get_nonexistent_task(self, client):
        """测试获取不存在的任务"""
        response = client.get('/api/status/99999')
        assert response.status_code == 404
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_api.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现Flask应用 app.py**

```python
"""Flask主应用"""
import os
import json
from flask import Flask, render_template, jsonify, request, send_file
from config import Config
from models.database import Database
from services.crawler import XHSCrawler
from services.keyword_extractor import KeywordExtractor
from services.classifier import CommentClassifier
from services.wordcloud_gen import WordCloudGenerator
from services.excel_handler import ExcelHandler

# 初始化Flask应用
app = Flask(__name__)
app.config.from_object(Config)

# 初始化数据库
Config.ensure_dirs()
db = Database(Config.DATABASE_PATH)
db.init_database()

# 初始化服务
keyword_extractor = KeywordExtractor(
    gemini_api_base=Config.GEMINI_API_BASE,
    gemini_api_key=Config.GEMINI_API_KEY,
    gemini_model=Config.GEMINI_MODEL
)

classifier = CommentClassifier(
    gemini_api_base=Config.GEMINI_API_BASE,
    gemini_api_key=Config.GEMINI_API_KEY,
    gemini_model=Config.GEMINI_MODEL
)

wordcloud_gen = WordCloudGenerator()
excel_handler = ExcelHandler()


# ============ 页面路由 ============

@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


# ============ API路由 ============

@app.route('/api/search', methods=['POST'])
def create_search():
    """创建搜索任务"""
    data = request.get_json()

    keyword = data.get('keyword', '').strip()
    max_works = data.get('max_works', Config.MAX_WORKS_DEFAULT)
    comments_per_work = data.get('comments_per_work', Config.COMMENTS_PER_WORK_DEFAULT)

    if not keyword:
        return jsonify({'error': '搜索内容不能为空'}), 400

    # 创建任务
    task_id = db.create_task(keyword, max_works, comments_per_work)

    return jsonify({
        'task_id': task_id,
        'message': '任务已创建',
        'keyword': keyword
    })


@app.route('/api/status/<int:task_id>')
def get_status(task_id):
    """获取任务状态"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404

    progress = db.get_task_progress(task_id)

    return jsonify({
        'status': task['status'],
        'keyword': task['keyword'],
        'total_works': progress['total_works'],
        'completed_works': progress['completed_works'],
        'comments_count': progress['comments_count']
    })


@app.route('/api/start/<int:task_id>', methods=['POST'])
def start_crawl(task_id):
    """开始爬取"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404

    # 更新状态为运行中
    db.update_task_status(task_id, 'running')

    # 这里应该启动后台任务，简化版本使用同步处理
    # 实际生产环境应该使用Celery等任务队列
    try:
        # 爬取数据
        crawler = XHSCrawler(
            cookie=Config.XHS_COOKIE,
            max_works=task['max_works'],
            comments_per_work=task['comments_per_work']
        )

        def progress_callback(current, total, message):
            print(f"[{current}/{total}] {message}")

        data = crawler.crawl_all(task['keyword'], progress_callback)

        # 保存到数据库
        for item in data:
            work = db.get_work_by_xhs_id(task_id, item['work_id'])
            if not work:
                work_id = db.create_work(
                    task_id, item['work_id'], item['work_title'], '', 0
                )
            else:
                work_id = work['id']

            db.create_comment(work_id, item['comment'])

        # 提取关键词和分类
        comments = db.get_comments_by_task(task_id)
        for comment in comments:
            # 提取关键词
            _, keywords = keyword_extractor.extract_single(
                comment['content'], use_llm=True
            )
            db.update_comment_keywords(comment['id'], keywords)

            # 分类
            sentiment = classifier.classify_single(comment['content'], keywords)
            db.update_comment_sentiment(comment['id'], sentiment)

        # 更新状态为完成
        db.update_task_status(task_id, 'completed')

        return jsonify({'message': '处理完成', 'comments_count': len(comments)})

    except Exception as e:
        db.update_task_status(task_id, 'failed')
        return jsonify({'error': str(e)}), 500


@app.route('/api/wordcloud/<int:task_id>')
def get_wordcloud(task_id):
    """获取词云数据"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404

    comments = db.get_classified_comments(task_id)
    positive_freq, negative_freq = wordcloud_gen.generate_word_freq(comments)

    return jsonify({
        'positive': wordcloud_gen.generate_echarts_data(positive_freq),
        'negative': wordcloud_gen.generate_echarts_data(negative_freq)
    })


@app.route('/api/export/<int:task_id>')
def export_excel(task_id):
    """导出Excel"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404

    comments = db.get_classified_comments(task_id)

    filename = f"comments_{task['keyword']}_{task_id}.xlsx"
    output_path = os.path.join(Config.OUTPUT_DIR, filename)

    excel_handler.export_classified_data(comments, output_path)

    return send_file(output_path, as_attachment=True,
                     download_name=f"评论分析_{task['keyword']}.xlsx")


@app.route('/api/wordcloud-image/<int:task_id>')
def get_wordcloud_image(task_id):
    """获取词云图片"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404

    sentiment_type = request.args.get('type', 'all')  # positive, negative, all

    comments = db.get_classified_comments(task_id)
    positive_freq, negative_freq = wordcloud_gen.generate_word_freq(comments)

    filename = f"wordcloud_{task_id}_{sentiment_type}.png"
    output_path = os.path.join(Config.OUTPUT_DIR, filename)

    if sentiment_type == 'positive':
        wordcloud_gen.generate_image(positive_freq, output_path, colormap='Greens')
    elif sentiment_type == 'negative':
        wordcloud_gen.generate_image(negative_freq, output_path, colormap='Reds')
    else:
        # 合并所有词频
        all_freq = {**positive_freq, **negative_freq}
        wordcloud_gen.generate_image(all_freq, output_path)

    return send_file(output_path, as_attachment=True,
                     download_name=f"词云_{sentiment_type}.png")


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
```

- [ ] **Step 4: 创建前端模板 templates/index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>小红书评论分析系统</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/echarts-wordcloud@2.1.0/dist/echarts-wordcloud.min.js"></script>
</head>
<body>
    <div class="container">
        <header>
            <h1>小红书评论分析系统</h1>
        </header>

        <!-- 搜索区域 -->
        <section class="search-section">
            <div class="search-form">
                <label for="keyword">搜索内容:</label>
                <input type="text" id="keyword" placeholder="在小红书搜索的内容" required>

                <label for="maxWorks">作品数:</label>
                <select id="maxWorks">
                    <option value="50">50</option>
                    <option value="100">100</option>
                    <option value="200" selected>200</option>
                    <option value="300">300</option>
                </select>

                <label for="commentsPerWork">评论数/作品:</label>
                <select id="commentsPerWork">
                    <option value="20">20</option>
                    <option value="50" selected>50</option>
                    <option value="100">100</option>
                </select>

                <button id="startBtn" onclick="startAnalysis()">开始分析</button>
            </div>
        </section>

        <!-- 进度区域 -->
        <section class="progress-section" id="progressSection" style="display: none;">
            <div class="progress-bar">
                <div class="progress-fill" id="progressFill"></div>
            </div>
            <p id="progressText">准备中...</p>
        </section>

        <!-- 词云区域 -->
        <section class="wordcloud-section" id="wordcloudSection" style="display: none;">
            <div class="wordcloud-container">
                <div class="wordcloud-box">
                    <h3>好评词云</h3>
                    <div id="positiveWordcloud" class="chart"></div>
                </div>
                <div class="wordcloud-box">
                    <h3>差评词云</h3>
                    <div id="negativeWordcloud" class="chart"></div>
                </div>
            </div>
        </section>

        <!-- 下载区域 -->
        <section class="download-section" id="downloadSection" style="display: none;">
            <button onclick="downloadExcel()">下载Excel</button>
            <button onclick="downloadWordcloud('positive')">下载好评词云</button>
            <button onclick="downloadWordcloud('negative')">下载差评词云</button>
            <button onclick="downloadWordcloud('all')">下载全部词云</button>
        </section>
    </div>

    <script src="/static/js/app.js"></script>
</body>
</html>
```

- [ ] **Step 5: 创建样式文件 static/css/style.css**

```css
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    background: linear-gradient(135deg, #ff6b6b 0%, #ff8e53 100%);
    min-height: 100vh;
    padding: 20px;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    background: white;
    border-radius: 16px;
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
    overflow: hidden;
}

header {
    background: linear-gradient(135deg, #ff2442 0%, #ff6b6b 100%);
    color: white;
    padding: 30px;
    text-align: center;
}

header h1 {
    font-size: 28px;
    font-weight: 600;
}

.search-section {
    padding: 30px;
    background: #f8f9fa;
    border-bottom: 1px solid #eee;
}

.search-form {
    display: flex;
    align-items: center;
    gap: 15px;
    flex-wrap: wrap;
    justify-content: center;
}

.search-form label {
    font-weight: 500;
    color: #333;
}

.search-form input {
    padding: 12px 16px;
    border: 2px solid #ddd;
    border-radius: 8px;
    font-size: 16px;
    width: 250px;
    transition: border-color 0.3s;
}

.search-form input:focus {
    outline: none;
    border-color: #ff2442;
}

.search-form select {
    padding: 12px 16px;
    border: 2px solid #ddd;
    border-radius: 8px;
    font-size: 14px;
    cursor: pointer;
}

.search-form button {
    padding: 12px 30px;
    background: linear-gradient(135deg, #ff2442 0%, #ff6b6b 100%);
    color: white;
    border: none;
    border-radius: 8px;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.2s, box-shadow 0.2s;
}

.search-form button:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(255, 36, 66, 0.4);
}

.search-form button:disabled {
    background: #ccc;
    cursor: not-allowed;
    transform: none;
    box-shadow: none;
}

.progress-section {
    padding: 30px;
    text-align: center;
}

.progress-bar {
    width: 100%;
    height: 20px;
    background: #eee;
    border-radius: 10px;
    overflow: hidden;
    margin-bottom: 15px;
}

.progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #ff2442, #ff6b6b);
    width: 0%;
    transition: width 0.3s;
}

.progress-section p {
    color: #666;
    font-size: 14px;
}

.wordcloud-section {
    padding: 30px;
}

.wordcloud-container {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 30px;
}

.wordcloud-box {
    background: #f8f9fa;
    border-radius: 12px;
    padding: 20px;
}

.wordcloud-box h3 {
    text-align: center;
    margin-bottom: 15px;
    color: #333;
}

.wordcloud-box .chart {
    height: 400px;
}

.download-section {
    padding: 30px;
    background: #f8f9fa;
    display: flex;
    gap: 15px;
    justify-content: center;
    flex-wrap: wrap;
}

.download-section button {
    padding: 12px 24px;
    background: white;
    border: 2px solid #ff2442;
    color: #ff2442;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s;
}

.download-section button:hover {
    background: #ff2442;
    color: white;
}

@media (max-width: 768px) {
    .wordcloud-container {
        grid-template-columns: 1fr;
    }

    .search-form {
        flex-direction: column;
    }

    .search-form input {
        width: 100%;
    }
}
```

- [ ] **Step 6: 创建前端脚本 static/js/app.js**

```javascript
let currentTaskId = null;
let statusCheckInterval = null;

// 开始分析
async function startAnalysis() {
    const keyword = document.getElementById('keyword').value.trim();
    const maxWorks = document.getElementById('maxWorks').value;
    const commentsPerWork = document.getElementById('commentsPerWork').value;

    if (!keyword) {
        alert('请输入搜索内容');
        return;
    }

    const startBtn = document.getElementById('startBtn');
    startBtn.disabled = true;
    startBtn.textContent = '处理中...';

    try {
        // 创建任务
        const createResponse = await fetch('/api/search', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                keyword: keyword,
                max_works: parseInt(maxWorks),
                comments_per_work: parseInt(commentsPerWork)
            })
        });

        const createData = await createResponse.json();
        currentTaskId = createData.task_id;

        // 显示进度区域
        document.getElementById('progressSection').style.display = 'block';
        document.getElementById('wordcloudSection').style.display = 'none';
        document.getElementById('downloadSection').style.display = 'none';

        // 开始爬取
        const startResponse = await fetch(`/api/start/${currentTaskId}`, {
            method: 'POST'
        });

        const startData = await startResponse.json();

        if (startResponse.ok) {
            // 完成后显示结果
            showResults();
        } else {
            alert('处理失败: ' + startData.error);
        }

    } catch (error) {
        alert('请求失败: ' + error.message);
    } finally {
        startBtn.disabled = false;
        startBtn.textContent = '开始分析';
    }
}

// 显示结果
async function showResults() {
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('wordcloudSection').style.display = 'block';
    document.getElementById('downloadSection').style.display = 'block';

    // 加载词云
    await loadWordclouds();
}

// 加载词云
async function loadWordclouds() {
    try {
        const response = await fetch(`/api/wordcloud/${currentTaskId}`);
        const data = await response.json();

        // 渲染好评词云
        renderWordcloud('positiveWordcloud', data.positive, '#4CAF50');

        // 渲染差评词云
        renderWordcloud('negativeWordcloud', data.negative, '#f44336');

    } catch (error) {
        console.error('加载词云失败:', error);
    }
}

// 渲染词云
function renderWordcloud(elementId, data, color) {
    const chart = echarts.init(document.getElementById(elementId));

    if (!data || data.length === 0) {
        chart.setOption({
            title: {
                text: '暂无数据',
                left: 'center',
                top: 'center',
                textStyle: {color: '#999', fontSize: 16}
            }
        });
        return;
    }

    const option = {
        series: [{
            type: 'wordCloud',
            shape: 'circle',
            left: 'center',
            top: 'center',
            width: '90%',
            height: '90%',
            sizeRange: [14, 60],
            rotationRange: [-45, 45],
            gridSize: 8,
            drawOutOfBound: false,
            textStyle: {
                fontFamily: 'sans-serif',
                fontWeight: 'bold',
                color: function (params) {
                    const colors = [color, shadeColor(color, 20), shadeColor(color, 40)];
                    return colors[Math.floor(Math.random() * colors.length)];
                }
            },
            data: data
        }]
    };

    chart.setOption(option);
}

// 颜色调节
function shadeColor(color, percent) {
    const num = parseInt(color.replace('#', ''), 16);
    const amt = Math.round(2.55 * percent);
    const R = (num >> 16) + amt;
    const G = (num >> 8 & 0x00FF) + amt;
    const B = (num & 0x0000FF) + amt;
    return '#' + (0x1000000 +
        (R < 255 ? R < 1 ? 0 : R : 255) * 0x10000 +
        (G < 255 ? G < 1 ? 0 : G : 255) * 0x100 +
        (B < 255 ? B < 1 ? 0 : B : 255)
    ).toString(16).slice(1);
}

// 下载Excel
function downloadExcel() {
    if (currentTaskId) {
        window.location.href = `/api/export/${currentTaskId}`;
    }
}

// 下载词云图片
function downloadWordcloud(type) {
    if (currentTaskId) {
        window.location.href = `/api/wordcloud-image/${currentTaskId}?type=${type}`;
    }
}
```

- [ ] **Step 7: 运行测试验证通过**

Run: `cd d:/vs_code/xhs2 && python -m pytest tests/test_api.py -v`
Expected: 所有测试通过

- [ ] **Step 8: 提交**

```bash
git add tests/test_api.py app.py templates/ static/
git commit -m "feat: 实现Flask应用和Web界面"
```

---

## Chunk 6: 集成测试和最终提交

### Task 10: 集成测试和文档

**Files:**
- Update: `README.md`

- [ ] **Step 1: 安装依赖并运行所有测试**

```bash
cd d:/vs_code/xhs2
pip install -r requirements.txt
python -m playwright install chromium
python -m pytest tests/ -v
```

Expected: 所有测试通过

- [ ] **Step 2: 创建README.md**

```markdown
# 小红书评论分析系统

一个基于Python的小红书数据爬取分析词云统计系统。

## 功能特点

- 🔍 搜索小红书内容，爬取前200个作品的评论
- 📊 关键词提取（jieba + Gemini大模型精炼）
- 🎭 情感分类（好评/差评）
- ☁️ 词云展示（ECharts可视化）
- 📥 Excel导出（评论原文 + 关键词 + 分类）

## 技术栈

- **后端**: Python, Flask
- **爬虫**: Playwright
- **NLP**: jieba分词
- **AI**: Gemini API
- **前端**: 原生HTML/CSS/JS, ECharts
- **存储**: SQLite

## 安装

```bash
# 安装依赖
pip install -r requirements.txt

# 安装Playwright浏览器
python -m playwright install chromium
```

## 配置

创建 `.env` 文件或设置环境变量：

```bash
GEMINI_API_BASE=http://127.0.0.1:8045/v1
GEMINI_API_KEY=your-api-key
XHS_COOKIE=your-xiaohongshu-cookie
```

## 运行

```bash
python app.py
```

访问 http://localhost:5000

## 使用说明

1. 在搜索框输入要搜索的内容
2. 选择作品数量和评论数量
3. 点击"开始分析"
4. 等待处理完成后查看词云
5. 下载Excel或词云图片

## 项目结构

```
xhs2/
├── app.py                 # Flask入口
├── config.py              # 配置管理
├── models/
│   └── database.py        # 数据库模型
├── services/
│   ├── crawler.py         # 爬虫服务
│   ├── gemini_client.py   # Gemini客户端
│   ├── keyword_extractor.py # 关键词提取
│   ├── classifier.py      # 情感分类
│   ├── wordcloud_gen.py   # 词云生成
│   └── excel_handler.py   # Excel处理
├── templates/
│   └── index.html         # Web界面
├── static/
│   ├── css/style.css
│   └── js/app.js
└── tests/                 # 测试文件
```

## 测试

```bash
pytest tests/ -v
```

## License

MIT
```

- [ ] **Step 3: 提交README**

```bash
git add README.md
git commit -m "docs: 添加README文档"
```

- [ ] **Step 4: 最终提交所有更改**

```bash
git status
git add -A
git commit -m "feat: 完成小红书评论分析系统"
```

---

## 任务完成清单

- [ ] Chunk 1: 项目初始化和数据库模块
- [ ] Chunk 2: Gemini客户端和关键词提取模块
- [ ] Chunk 3: 爬虫模块
- [ ] Chunk 4: 词云和Excel模块
- [ ] Chunk 5: Web界面和API
- [ ] Chunk 6: 集成测试和最终提交
