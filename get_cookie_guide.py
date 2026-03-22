"""
Cookie获取工具
===============
使用方法：
1. 运行此脚本，会打开一个浏览器窗口
2. 在浏览器中登录小红书账号
3. 登录成功后，回到此命令行窗口按回车
4. 脚本会自动提取Cookie并显示
5. 将Cookie复制到系统设置页面保存
"""

import asyncio
from playwright.async_api import async_playwright

async def get_cookie():
    print("=" * 60)
    print("小红书Cookie获取工具")
    print("=" * 60)
    print("\n请按以下步骤操作：")
    print("1. 浏览器窗口将自动打开小红书登录页面")
    print("2. 请在浏览器中完成登录（扫码或账号密码）")
    print("3. 登录成功后，回到此���口按回车键")
    print("-" * 60)

    async with async_playwright() as p:
        # 启动浏览器（非headless模式）
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()

        # ��开小红书首页
        print("\n[1] 正在打开小红书...")
        try:
            await page.goto("https://www.xiaohongshu.com", wait_until='domcontentloaded', timeout=60000)
        except:
            print("   页面加载超时，但可以继续操作")

        print("\n[2] 请在浏览器中完成登录...")
        print("    登录页面已打开，请扫码或输入账号密码登录")
        print("    登录成功后，按回车键继续...")

        # 等待用户输入
        input()

        # 获取Cookie
        print("\n[3] 正在提取Cookie...")
        cookies = await context.cookies()

        # 格式化Cookie字符串
        cookie_str = '; '.join([f"{c['name']}={c['value']}" for c in cookies if c['domain'].endswith('xiaohongshu.com')])

        print("\n" + "=" * 60)
        print("Cookie获取成功！")
        print("=" * 60)
        print("\n请复制以下Cookie到系统设置页面：\n")
        print("-" * 60)
        print(cookie_str)
        print("-" * 60)
        print("\n提示：Cookie很长，确保完整复制")

        # 保存到文件
        with open('new_cookie.txt', 'w', encoding='utf-8') as f:
            f.write(cookie_str)
        print("\nCookie也已保存到 new_cookie.txt 文件")

        await browser.close()
        print("\n[完成]")

if __name__ == '__main__':
    asyncio.run(get_cookie())
