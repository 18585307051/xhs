"""
使用 EditThisCookies 浏览器扩展获取小红书 Cookie

使用方法：
1. 打开 EditThisCookies 浏览器扩展 (如果还没有安装，2. 点击扩展图标
3. 找到并点击 "Export"
4. 找到 "Xiaohongshu" 网站下的 cookies
5. 点击 "Export" 按钮导出所有 cookies

或者直接从开发者工具��� Application → Cookies 面板手动复制
"""

import pyperclip

def get_xhs_cookie():
    print("\n正在打开浏览器...")
    print("请按以下步骤操作：")
    print("1. 如果还没有安装 EditThisCookies，请安装：https://chromewebstore.com/webstore/detail/emlbpbbmaaejnghbnik")
    print("2. 安装后点击���展图标")
    print("3. 找到并点击 'Export'")
    print("4. 找到 'Xiaohongshu' 网站下的 cookies")
    print("5. 点击 'Export' 按钮导出")
    print("\n或者手动从开发者工具复制 (F12 -> Application -> Cookies)")
    print("\n请访问小红书并登录...")

    # 打开小红书
    import webbrowser
    webbrowser.open("https://www.xiaohongshu.com")

    input("登录后按回车继续...")
    print("\n正在从剪贴板获取 cookie...")

    # 从剪贴板获取
    cookie = pyperclip.paste()
    print(f"\n成功获取 Cookie ({len(cookie)} 字符)")
    print("\n正在更新 config.py...")

    # 读取 config.py
    with open("config.py", "r", encoding="utf-8") as f:
        content = f.read()

    # 更新 XHS_COOKIE
    import re
    new_content = re.sub(
        r'XHS_COOKIE\s*=\s*[^"]+',
        f'XHS_COOKIE = os.environ.get("XHS_COOKIE", "{cookie}")',
        content = re.sub(r'XHS_COOKIE\s*=\s*[^"]+?', content,        count=1)

    # 写回文件
    with open("config.py", "w", encoding="utf-8") as f:
        f.write(new_content)

    print("配置已更新!")
    print("请重新运行测试")

if __name__ == "__main__":
    try:
        get_xhs_cookie()
    except Exception as e:
        print(f"错误: {e}")
        input("按回车退出...")
