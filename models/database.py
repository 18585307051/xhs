"""数据库模块 - SQLite模型和操作"""
import sqlite3
import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any


class Database:
    """SQLite数据库管理类"""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据��连接"""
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
                uuid TEXT UNIQUE NOT NULL,
                work_id INTEGER NOT NULL,
                search_keyword TEXT,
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

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """获取所有任务列表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM search_tasks
            ORDER BY created_at DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def update_task_progress(self, task_id: int, current: int, total: int, message: str = '') -> None:
        """更新任务进度信息（存储在内存中或临时字段）"""
        # 由于表结构没有progress字段，这里只在内存中跟踪
        # 实际进度通过works和comments数量计算
        pass

    def update_work_crawl_status_by_xhs_id(self, xhs_work_id: str, status: str) -> None:
        """通过小红书作品ID更新爬取状态"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE works SET crawl_status = ? WHERE xhs_work_id = ?
        ''', (status, xhs_work_id))
        conn.commit()
        conn.close()

    def create_comment_full(self, task_id: int, xhs_work_id: str, content: str,
                            keywords: str = '', sentiment: str = '',
                            search_keyword: str = '', author: str = '',
                            like_count: int = 0, work_title: str = '') -> int:
        """创建完整评论记录（包含关键词和情感）"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # 获取或创建work
        cursor.execute('''
            SELECT id FROM works WHERE task_id = ? AND xhs_work_id = ?
        ''', (task_id, xhs_work_id))
        row = cursor.fetchone()

        if row:
            work_id = row[0]
            # 更新work信息
            if work_title or author or like_count:
                cursor.execute('''
                    UPDATE works SET title = COALESCE(NULLIF(?, ''), title),
                                     author = COALESCE(NULLIF(?, ''), author),
                                     like_count = CASE WHEN ? > 0 THEN ? ELSE like_count END
                    WHERE id = ?
                ''', (work_title, author, like_count, like_count, work_id))
        else:
            cursor.execute('''
                INSERT INTO works (task_id, xhs_work_id, title, author, like_count, crawl_status)
                VALUES (?, ?, ?, ?, ?, 'completed')
            ''', (task_id, xhs_work_id, work_title, author, like_count))
            work_id = cursor.lastrowid

        # 生成UUID
        comment_uuid = str(uuid.uuid4())

        # 创建评论
        cursor.execute('''
            INSERT INTO comments (uuid, work_id, search_keyword, content, keywords, sentiment)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (comment_uuid, work_id, search_keyword, content, keywords, sentiment))
        comment_id = cursor.lastrowid

        conn.commit()
        conn.close()
        return comment_id

    def get_comments_full_for_export(self, task_id: int) -> List[Dict[str, Any]]:
        """获取完整的评论数据用于Excel导出"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT
                c.uuid,
                c.search_keyword,
                c.content,
                c.keywords,
                c.sentiment,
                w.xhs_work_id,
                w.title as work_title,
                w.author,
                w.like_count
            FROM comments c
            JOIN works w ON c.work_id = w.id
            WHERE w.task_id = ?
            ORDER BY c.id
        ''', (task_id,))
        rows = cursor.fetchall()
        conn.close()

        result = []
        for row in rows:
            result.append({
                'uuid': row['uuid'],
                'search_keyword': row['search_keyword'],
                'xhs_work_id': row['xhs_work_id'],
                'work_title': row['work_title'],
                'author': row['author'],
                'like_count': row['like_count'],
                'content': row['content'],
                'keywords': row['keywords'],
                'sentiment': row['sentiment']
            })
        return result

    def delete_task(self, task_id: int) -> bool:
        """删除任务及其关联数据"""
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            # 删除评论
            cursor.execute('''
                DELETE FROM comments WHERE work_id IN
                (SELECT id FROM works WHERE task_id = ?)
            ''', (task_id,))

            # 删除作品
            cursor.execute('DELETE FROM works WHERE task_id = ?', (task_id,))

            # 删除任务
            cursor.execute('DELETE FROM search_tasks WHERE id = ?', (task_id,))

            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            return False
        finally:
            conn.close()
