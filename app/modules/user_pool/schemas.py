"""
用户池 API 端点的 Pydantic 模式定义。
"""

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(..., min_length=1, max_length=128)
    cookies: str = Field(..., description="原始 Cookie 字符串（存储时会加密）")
    session_id: str | None = None
    refresh_token: str | None = None
    device_id: str = ""
    user_agent: str | None = None
    max_requests_per_minute: int = 30


class UserUpdate(BaseModel):
    cookies: str | None = None
    session_id: str | None = None
    refresh_token: str | None = None
    device_id: str | None = None
    user_agent: str | None = None
    max_requests_per_minute: int | None = None


class UserResponse(BaseModel):
    username: str
    status: str
    requests_this_minute: int
    max_requests_per_minute: int
    device_id: str
    has_cookies: bool
    has_session_id: bool
    has_refresh_token: bool

    class Config:
        from_attributes = True


class PoolHealth(BaseModel):
    total: int
    reserve: int
    status_breakdown: dict[str, int]
    available: int
