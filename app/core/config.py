"""
全局配置 —— 通过 pydantic-settings 从环境变量 /.env 读取。
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────────────
    APP_NAME: str = "TikTok 英国站选品分析系统"
    APP_SECRET_KEY: str = "change-me-to-a-random-secret-key"
    DEBUG: bool = False

    # ── Database ──────────────────────────────────────────────
    DB_TYPE: str = "sqlite"  # "sqlite" 用于演示，"mysql" 用于生产环境
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "your_db_password"
    DB_DATABASE: str = "tiktok_trending"

    @property
    def DATABASE_URL(self) -> str:
        if self.DB_TYPE == "sqlite":
            return "sqlite+aiosqlite:///./data/tiktok_trending.db"
        return (
            f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"
            "?charset=utf8mb4"
        )

    @property
    def DATABASE_URL_SYNC(self) -> str:
        """供 alembic / CLI 工具使用的同步驱动连接地址。"""
        if self.DB_TYPE == "sqlite":
            return "sqlite:///./data/tiktok_trending.db"
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"
            "?charset=utf8mb4"
        )

    # ── DeepSeek / AI ─────────────────────────────────────────
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # ── AES ───────────────────────────────────────────────────
    AES_SECRET_KEY: str = (
        "0123456789abcdef0123456789abcdef"
        "0123456789abcdef0123456789abcdef"
    )

    # ── Crawler ───────────────────────────────────────────────
    CRAWLER_BASE_DELAY: float = 1.0
    CRAWLER_MAX_CONCURRENT: int = 5
    CRAWLER_REQUEST_TIMEOUT: int = 30

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # 容忍多余的环境变量


@lru_cache()
def get_settings() -> Settings:
    return Settings()
