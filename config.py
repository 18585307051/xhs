"""配置管理模块"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    # Gemini API 配置
    GEMINI_API_BASE = os.environ.get("GEMINI_API_BASE", "http://127.0.0.1:8045/v1")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "sk-3408722146534b93a631e9512decd04d")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash")

    # 小红书 Cookie
    XHS_COOKIE = os.environ.get("XHS_COOKIE", "abRequestId=d69d854a-f613-59c2-9213-d19d4c28c6fa; a1=1979f7b974ew1o5mmchhhmwyu0gkiavzve724jl4250000925504; webId=e6bf8e993f028f43ed0db631251ad503; gid=yjWjiWDjdqhjyjWjiWDjWdV14dEyl266SxxxW4J6Ev78kJ28T30hu4888jJ22848WfdWS2fY; customerClientId=811227024102266; x-user-id-creator.xiaohongshu.com=6087b7ff000000000101efca; xsecappid=xhs-pc-web; webBuild=6.0.0; acw_tc=0a4a84f817734171354808829e41cfa3851978cb479fe8abbe3521527cba55; websectiga=9730ffafd96f2d09dc024760e253af6ab1feb0002827740b95a255ddf6847fc8; sec_poison_id=98b7f85e-a70a-4b91-93a8-d984bda23c40; web_session=040069b4aa4cc87d5af1847c813b4b774d1ee4; id_token=VjEAAMqCLQlqgVev7VPCq0beAtZ9w5F4LMlKMcCuo8fA9jDV8f/hnTJFWbqB0DxYnfQxqiog1svp9Zcb2u1TdEGHmYhYyA02f5NpA3IJAGLV1y4zLnbj0M7ezpDr6N9owNtkXM96; unread={%22ub%22:%2269b3689f0000000016008a15%22%2C%22ue%22:%2269b3ec64000000001a03712e%22%2C%22uc%22:34}; loadts=1773417875672")

    # 数据库
    DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "data", "xhs_analyzer.db"))

    # 输出目录
    OUTPUT_DIR = os.environ.get("OUTPUT_DIR", os.path.join(BASE_DIR, "output"))

    # 爬虫配置
    MAX_WORKS_DEFAULT = 200
    COMMENTS_PER_WORK_DEFAULT = 50

    # 分类配置
    CLASSIFY_BATCH_SIZE = 50

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        os.makedirs(os.path.dirname(cls.DATABASE_PATH), exist_ok=True)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
