"""
异步 SQLAlchemy 引擎与会话工厂。

同时支持 MySQL（生产环境）和 SQLite（演示/开发环境）。
"""

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

# Ensure data directory exists for SQLite
if settings.DB_TYPE == "sqlite":
    Path("data").mkdir(exist_ok=True)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """所有 ORM 模型的声明式基类。"""


async def init_db():
    """创建所有表（SQLite 自动迁移；MySQL 使用 schema.sql）。"""
    if settings.DB_TYPE == "sqlite":
        async with engine.begin() as conn:
            from app.models import Product, DailySalesSnapshot, AIAnalysisReport  # noqa — register models
            await conn.run_sync(Base.metadata.create_all)
