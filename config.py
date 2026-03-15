"""配置管理模块"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    # Gemini API 配置
    GEMINI_API_BASE = os.environ.get("GEMINI_API_BASE", "http://127.0.0.1:8045/v1")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "sk-3408722146534b93a631e9512decd04d")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash")

    # 小红书 Cookie
    XHS_COOKIE = os.environ.get("XHS_COOKIE", "abRequestId=d69d854a-f613-59c2-9213-d19d4c28c6fa; a1=1979f7b974ew1o5mmchhhmwyu0gkiavzve724jl4250000925504; webId=e6bf8e993f028f43ed0db631251ad503; gid=yjWjiWDjdqhjyjWjiWDjWdV14dEyl266SxxxW4J6Ev78kJ28T30hu4888jJ22848WfdWS2fY; customerClientId=811227024102266; x-user-id-creator.xiaohongshu.com=6087b7ff000000000101efca; xsecappid=xhs-pc-web; webBuild=6.0.0; acw_tc=0ad5916f17735859318832134e5becb8c3616d047a1fa1905873ca85587cf7; web_session=040069b8e599bd2645a7458e833b4b228420fa; id_token=VjEAAO0YaMXeMHVaDA6c5MQD6aesbCugvscVVJrMbfc48VurVN+C7ibGt5WDDfLOeB38/Vw99dbzkc2T7hy8QEuhPqaW21hzSSMV4v07mD/l79WhedtTbG9o58R3n0NwWWp+X0dU; unread={%22ub%22:%2269a7a0cc000000001d01236c%22%2C%22ue%22:%2269b6a1ba000000002100606c%22%2C%22uc%22:20}; websectiga=f47eda31ec99545da40c2f731f0630efd2b0959e1dd10d5fedac3dce0bd1e04d; sec_poison_id=dece1915-07be-47b8-900c-7abcc4c47190; loadts=1773587096619")

    # 数据库
    DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "data", "xhs_analyzer.db"))

    # 输出目录
    OUTPUT_DIR = os.environ.get("OUTPUT_DIR", os.path.join(BASE_DIR, "output"))

    # 爬虫配置
    MAX_WORKS_DEFAULT = 20
    COMMENTS_PER_WORK_DEFAULT = 10

    # 分类配置
    CLASSIFY_BATCH_SIZE = 5

    # 情感分析开关 (True=启用, False=暂停)
    ENABLE_SENTIMENT_ANALYSIS = False

    USE_LLM = False
     

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        os.makedirs(os.path.dirname(cls.DATABASE_PATH), exist_ok=True)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
