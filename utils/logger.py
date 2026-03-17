"""日志工具模块"""
import os
import logging
from datetime import datetime
from typing import Optional


class DailyLogger:
    """按天分割的日志记录器"""

    _instances = {}

    def __new__(cls, name: str = "xhs"):
        if name not in cls._instances:
            cls._instances[name] = super().__new__(cls)
            cls._instances[name]._initialized = False
        return cls._instances[name]

    def __init__(self, name: str = "xhs"):
        if self._initialized:
            return
        self._initialized = True
        self.name = name
        self.logger = None
        self.current_date = None
        self.log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
        self._ensure_log_dir()
        self._setup_logger()

    def _ensure_log_dir(self):
        """确保日志目录存在"""
        os.makedirs(self.log_dir, exist_ok=True)

    def _get_log_file(self) -> str:
        """获取当天的日志文件路径"""
        today = datetime.now().strftime('%Y-%m-%d')
        return os.path.join(self.log_dir, f'{today}.log')

    def _setup_logger(self):
        """设置日志记录器"""
        today = datetime.now().strftime('%Y-%m-%d')
        if self.current_date == today and self.logger:
            return

        self.current_date = today

        # 创建新的logger
        self.logger = logging.getLogger(self.name)
        self.logger.setLevel(logging.DEBUG)

        # 清除旧的handlers
        self.logger.handlers.clear()

        # 文件handler
        log_file = self._get_log_file()
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)

        # 控制台handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 格式化
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def _check_date(self):
        """检查日期是否变化，如果变化则创建新日志文件"""
        today = datetime.now().strftime('%Y-%m-%d')
        if self.current_date != today:
            self._setup_logger()

    def debug(self, message: str):
        self._check_date()
        self.logger.debug(message)

    def info(self, message: str):
        self._check_date()
        self.logger.info(message)

    def warning(self, message: str):
        self._check_date()
        self.logger.warning(message)

    def error(self, message: str):
        self._check_date()
        self.logger.error(message)

    def critical(self, message: str):
        self._check_date()
        self.logger.critical(message)

    def exception(self, message: str):
        self._check_date()
        self.logger.exception(message)


# 创建全局日志实例
crawler_logger = DailyLogger("crawler")
task_logger = DailyLogger("task")
api_logger = DailyLogger("api")
classifier_logger = DailyLogger("classifier")


def get_logger(name: str = "xhs") -> DailyLogger:
    """获取日志记录器"""
    return DailyLogger(name)
