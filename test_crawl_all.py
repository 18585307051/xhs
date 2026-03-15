#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试爬虫 crawl_all 方法
"""

import sys
import io
import traceback

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

print("="*60)
print("测试爬虫 crawl_all 方法")
print("="*60)

from config import Config
print(f"\n[1] XHS_COOKIE 长度: {len(Config.XHS_COOKIE) if Config.XHS_COOKIE else 0}")

from services.crawler import XHSCrawler
print("[2] 爬虫模块导入成功")

# 创建爬虫实例
crawler = XHSCrawler(
    cookie=Config.XHS_COOKIE,
    max_works=3,  # 只爬3个作品测试
    comments_per_work=5,  # 每个作品只爬5条评论
    headless=True,
    db=None  # 不使用数据库
)
print("[3] 爬虫实例创建成功")

# 进度回调
def progress_callback(current, total, message):
    print(f"  进度: {current}/{total} - {message}")

print("\n[4] 开始爬取...")
try:
    data = crawler.crawl_all(
        keyword="新中国的希望",
        task_id=None,
        progress_callback=progress_callback
    )
    print(f"\n[OK] 爬取完成，获取 {len(data)} 条数据")
    if data:
        print(f"第一条: {data[0]}")
except Exception as e:
    print(f"\n[FAIL] 爬取失败: {e}")
    traceback.print_exc()
