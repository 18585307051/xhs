"""配置管理模块"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    # Gemini API 配置
    GEMINI_API_BASE = os.environ.get("GEMINI_API_BASE", "http://127.0.0.1:8045/v1")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "sk-3408722146534b93a631e9512decd04d")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash")

    # 小红书 Cookie
    XHS_COOKIE = os.environ.get("XHS_COOKIE", "abRequestId=d69d854a-f613-59c2-9213-d19d4c28c6fa; a1=1979f7b974ew1o5mmchhhmwyu0gkiavzve724jl4250000925504; webId=e6bf8e993f028f43ed0db631251ad503; gid=yjWjiWDjdqhjyjWjiWDjWdV14dEyl266SxxxW4J6Ev78kJ28T30hu4888jJ22848WfdWS2fY; customerClientId=811227024102266; web_session=040069b8e599bd2645a7458e833b4b228420fa; id_token=VjEAAO0YaMXeMHVaDA6c5MQD6aesbCugvscVVJrMbfc48VurVN+C7ibGt5WDDfLOeB38/Vw99dbzkc2T7hy8QEuhPqaW21hzSSMV4v07mD/l79WhedtTbG9o58R3n0NwWWp+X0dU; webBuild=6.0.0; acw_tc=0ad5954417736371323786838e623f4f9700872c0f770c3b2fa71cb0423deb; websectiga=16f444b9ff5e3d7e258b5f7674489196303a0b160e16647c6c2b4dcb609f4134; sec_poison_id=04f7c4db-38ee-49dd-8702-600d293d7333; customer-sso-sid=68c517617713502845992962lcyyvzbc0nbu0gal; x-user-id-creator.xiaohongshu.com=6991daf5000000001d0015f1; access-token-creator.xiaohongshu.com=customer.creator.AT-68c517617713502845976580fosalunwqfabe6as; galaxy_creator_session_id=vVeeBfLRAi3DTRC0t8blCvn01nEmikX8TBsA; galaxy.creator.beaker.session.id=1773637138494069739613; xsecappid=xhs-pc-web; loadts=1773637149534; unread={%22ub%22:%2269b446da000000002103ad1d%22%2C%22ue%22:%2269a6ea24000000001503b92c%22%2C%22uc%22:32}")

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

    #是否使用LLM精炼
    USE_LLM = False
     

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        os.makedirs(os.path.dirname(cls.DATABASE_PATH), exist_ok=True)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
