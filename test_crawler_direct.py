#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
直接测试爬虫模块
"""

import sys
import io
import traceback

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

print("="*60)
print("直接测试爬虫模块")
print("="*60)

# 检查配置
print("\n[1] 检查配置...")
from config import Config
print(f"XHS_COOKIE 长度: {len(Config.XHS_COOKIE) if Config.XHS_COOKIE else 0}")
print(f"GEMINI_API_KEY 长度: {len(Config.GEMINI_API_KEY) if Config.GEMINI_API_KEY else 0}")

if not Config.XHS_COOKIE or len(Config.XHS_COOKIE) < 50:
    print("[FAIL] XHS_COOKIE 未配置或太短!")
    print("请在 config.py 中配置 XHS_COOKIE 或设置环境变量")
    sys.exit(1)

# 导入爬虫
print("\n[2] 导入爬虫模块...")
try:
    from services.crawler import XHSCrawler
    print("[OK] 爬虫模块导入成功")
except Exception as e:
    print(f"[FAIL] 导入失败: {e}")
    traceback.print_exc()
    sys.exit(1)

# 初始化爬虫
print("\n[3] 初始化爬虫...")
try:
    crawler = XHSCrawler(Config.XHS_COOKIE)
    print("[OK] 爬虫初始化成功")
except Exception as e:
    print(f"[FAIL] 初始化失败: {e}")
    traceback.print_exc()
    sys.exit(1)

# 测试搜索
print("\n[4] 测试搜索功能 (关键词: 新中国的希望)...")
try:
    # 需要启动浏览器才能搜索
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, context, page = crawler._setup_browser(p)
        try:
            works = crawler.search("新中国的希望", page)
            print(f"[OK] 搜索完成，找到 {len(works)} 个作品")
            if works:
                print(f"第一个作品: {works[0].get('title', 'N/A')[:30]}...")
        finally:
            browser.close()
except Exception as e:
    print(f"[FAIL] 搜索失败: {e}")
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*60)
print("[OK] 爬虫模块测试通过!")
print("="*60)
