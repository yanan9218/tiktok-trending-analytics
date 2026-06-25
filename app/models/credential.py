"""
用户凭证数据库模型 — 持久化存储到 MySQL。
"""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserCredential(Base):
    """持久化的用户凭证记录。"""
    __tablename__ = "user_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False, comment="用户名"
    )
    cookies: Mapped[str] = mapped_column(Text, nullable=False, default="", comment="加密后的 Cookie")
    session_id: Mapped[str] = mapped_column(Text, nullable=False, default="", comment="加密后的 Session ID")
    refresh_token: Mapped[str] = mapped_column(Text, nullable=False, default="", comment="加密后的 Refresh Token")
    device_id: Mapped[str] = mapped_column(String(256), default="", comment="设备 ID")
    user_agent: Mapped[str] = mapped_column(String(512), default="", comment="User-Agent")
    max_requests_per_minute: Mapped[int] = mapped_column(Integer, default=30)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
