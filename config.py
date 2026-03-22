"""配置管理模块"""
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.py")

class Config:
    # Gemini API 配置
    GEMINI_API_BASE = os.environ.get("GEMINI_API_BASE", "http://127.0.0.1:8045/v1")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "sk-3408722146534b93a631e9512decd04d")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash")

    # 小红书 Cookie
    XHS_COOKIE = os.environ.get("XHS_COOKIE", "abRequestId=d69d854a-f613-59c2-9213-d19d4c28c6fa; a1=1979f7b974ew1o5mmchhhmwyu0gkiavzve724jl4250000925504; webId=e6bf8e993f028f43ed0db631251ad503; gid=yjWjiWDjdqhjyjWjiWDjWdV14dEyl266SxxxW4J6Ev78kJ28T30hu4888jJ22848WfdWS2fY; customerClientId=811227024102266; web_session=040069b8e599bd2645a7458e833b4b228420fa; id_token=VjEAAO0YaMXeMHVaDA6c5MQD6aesbCugvscVVJrMbfc48VurVN+C7ibGt5WDDfLOeB38/Vw99dbzkc2T7hy8QEuhPqaW21hzSSMV4v07mD/l79WhedtTbG9o58R3n0NwWWp+X0dU; customer-sso-sid=68c517617713502845992962lcyyvzbc0nbu0gal; x-user-id-creator.xiaohongshu.com=6991daf5000000001d0015f1; access-token-creator.xiaohongshu.com=customer.creator.AT-68c517617713502845976580fosalunwqfabe6as; galaxy_creator_session_id=vVeeBfLRAi3DTRC0t8blCvn01nEmikX8TBsA; galaxy.creator.beaker.session.id=1773637138494069739613; xsecappid=xhs-pc-web; webBuild=6.1.2; acw_tc=0a4a468717742015512186960e637275f40efca5ab0835c1781fe96fc7c4ad; websectiga=f3d8eaee8a8c63016320d94a1bd00562d516a5417bc43a032a80cbf70f07d5c0; sec_poison_id=c35caa67-8782-411c-92f0-3d877b39ae0f; loadts=1774201553396; unread={{%22ub%22:%2269be6075000000001d01bbeb%22%2C%22ue%22:%2269be6de20000000023006538%22%2C%22uc%22:26}}")

    # 数据库
    DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "data", "xhs_analyzer.db"))

    # 输出目录
    OUTPUT_DIR = os.environ.get("OUTPUT_DIR", os.path.join(BASE_DIR, "output"))

    # 爬虫配置
    MAX_WORKS_DEFAULT = 5
    COMMENTS_PER_WORK_DEFAULT = 10

    # 分类配置
    CLASSIFY_BATCH_SIZE = 5

    # 情感分析开关 (True=启用, False=暂停)
    ENABLE_SENTIMENT_ANALYSIS = True

    #是否使用LLM精炼
    USE_LLM = False


    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        os.makedirs(os.path.dirname(cls.DATABASE_PATH), exist_ok=True)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)


def update_llm_config(api_base: str, api_key: str, model: str, cookie: str = None, enable_sentiment: bool = True) -> bool:
    """更新大模型配置、Cookie和情感分析开关到config.py文件"""
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            content = f.read()

        # 更新三个配置项
        content = re.sub(
            r'GEMINI_API_BASE\s*=\s*os\.environ\.get\("GEMINI_API_BASE",\s*"[^"]*"\)',
            f'GEMINI_API_BASE = os.environ.get("GEMINI_API_BASE", "http://127.0.0.1:8045/v1")',
            content
        )
        content = re.sub(
            r'GEMINI_API_KEY\s*=\s*os\.environ\.get\("GEMINI_API_KEY",\s*"[^"]*"\)',
            f'GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "sk-3408722146534b93a631e9512decd04d")',
            content
        )
        content = re.sub(
            r'GEMINI_MODEL\s*=\s*os\.environ\.get\("GEMINI_MODEL",\s*"[^"]*"\)',
            f'GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash")',
            content
        )

        # 更新Cookie（如果提供了）
        if cookie is not None:
            # 转义Cookie中的特殊字符（用于正则替换）
            escaped_cookie = cookie.replace('\\', '\\\\').replace('"', '\\"')
            # 转义f-string中的花括号
            escaped_cookie_fstr = escaped_cookie.replace('{', '{{').replace('}', '}}')
            content = re.sub(
                r'XHS_COOKIE\s*=\s*os\.environ\.get\("XHS_COOKIE",\s*"[^"]*"\)',
                f'XHS_COOKIE = os.environ.get("XHS_COOKIE", "abRequestId=d69d854a-f613-59c2-9213-d19d4c28c6fa; a1=1979f7b974ew1o5mmchhhmwyu0gkiavzve724jl4250000925504; webId=e6bf8e993f028f43ed0db631251ad503; gid=yjWjiWDjdqhjyjWjiWDjWdV14dEyl266SxxxW4J6Ev78kJ28T30hu4888jJ22848WfdWS2fY; customerClientId=811227024102266; web_session=040069b8e599bd2645a7458e833b4b228420fa; id_token=VjEAAO0YaMXeMHVaDA6c5MQD6aesbCugvscVVJrMbfc48VurVN+C7ibGt5WDDfLOeB38/Vw99dbzkc2T7hy8QEuhPqaW21hzSSMV4v07mD/l79WhedtTbG9o58R3n0NwWWp+X0dU; customer-sso-sid=68c517617713502845992962lcyyvzbc0nbu0gal; x-user-id-creator.xiaohongshu.com=6991daf5000000001d0015f1; access-token-creator.xiaohongshu.com=customer.creator.AT-68c517617713502845976580fosalunwqfabe6as; galaxy_creator_session_id=vVeeBfLRAi3DTRC0t8blCvn01nEmikX8TBsA; galaxy.creator.beaker.session.id=1773637138494069739613; xsecappid=xhs-pc-web; webBuild=6.1.2; acw_tc=0a4a468717742015512186960e637275f40efca5ab0835c1781fe96fc7c4ad; websectiga=f3d8eaee8a8c63016320d94a1bd00562d516a5417bc43a032a80cbf70f07d5c0; sec_poison_id=c35caa67-8782-411c-92f0-3d877b39ae0f; loadts=1774201553396; unread={{%22ub%22:%2269be6075000000001d01bbeb%22%2C%22ue%22:%2269be6de20000000023006538%22%2C%22uc%22:26}}")',
                content
            )

        # 更新情感分析开关
        sentiment_value = 'True' if enable_sentiment else 'False'
        content = re.sub(
            r'ENABLE_SENTIMENT_ANALYSIS\s*=\s*(True|False)',
            f'ENABLE_SENTIMENT_ANALYSIS = {sentiment_value}',
            content
        )

        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            f.write(content)

        # 更新当前Config类的值
        Config.GEMINI_API_BASE = api_base
        Config.GEMINI_API_KEY = api_key
        Config.GEMINI_MODEL = model
        if cookie is not None:
            Config.XHS_COOKIE = cookie
        Config.ENABLE_SENTIMENT_ANALYSIS = enable_sentiment

        return True
    except Exception as e:
        print(f"更新配置失败: {e}")
        return False
