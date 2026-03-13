"""数据库模块测试"""
import pytest
import os
import tempfile
from models.database import Database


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
