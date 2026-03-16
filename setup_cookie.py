#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
小红书Cookie配置助手

使用方法：
1. 打开浏览器访问 https://www.xiaohongshu.com
2. 登录你的账号
3. 按F12打开开发者工具
4. 点击 "Application" 或 "应用程序" 标签
5. 左侧找到 "Cookies" -> "https://www.xiaohongshu.com"
6. 找到名为 "web_session" 的cookie，复制它的值
7. 或者点击任意请求，在 "Headers" 中找到 "Cookie:" 字段，复制整个值
8. 运行此脚本，粘贴cookie
"""

import sys
import io
import os

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def setup_cookie():
    print("="*60)
    print("小红书Cookie配置助手")
    print("="*60)

    print("\n请按照以下步骤获取Cookie:")
    print("1. 打开浏览器访问 https://www.xiaohongshu.com")
    print("2. 登录你的账号")
    print("3. 按F12打开开发者工具")
    print("4. 点击 'Network' 或 '网络' 标签")
    print("5. 刷新页面")
    print("6. 点击任意请求")
    print("7. 在 'Headers' 中找到 'Cookie:' 字段")
    print("8. 复制��个Cookie值")
    print()

    cookie = input("请粘贴Cookie (直接回车跳过): ").strip()

    if not cookie:
        print("\n跳过Cookie配置")
        return False

    # 创建.env文件
    env_content = f"XHS_COOKIE={cookie}\n"

    # 同时更新config.py的默认值
    print("\n正在更新配置...")

    # 写入.env文件
    with open(".env", "w", encoding="utf-8") as f:
        f.write(env_content)
    print("[OK] 已创建 .env 文件")

    # 更新config.py
    with open("config.py", "r", encoding="utf-8") as f:
        content = f.read()

    # 替换XHS_COOKIE行
    import re
    new_content = re.sub(
        r'XHS_COOKIE = os\.environ\.get\("XHS_COOKIE", "[^"]*"\)',
        f'XHS_COOKIE = os.environ.get("XHS_COOKIE", "{cookie}")',
        content
    )

    with open("config.py", "w", encoding="utf-8") as f:
        f.write(new_content)
    print("[OK] 已更新 config.py")

    print("\n配置完成!")
    print("请重新运行测试: python test_full_flow.py")
    return True

if __name__ == "__main__":
    try:
        setup_cookie()
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

    input("\n按回车键退出...")
