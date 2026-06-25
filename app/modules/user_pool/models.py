"""
用户凭证池 — 用于管理 TikTok 用户账户的内存模型。
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class UserStatus(str, Enum):
    ACTIVE = "active"
    RATE_LIMITED = "rate_limited"
    EXPIRED = "expired"
    BANNED = "banned"


@dataclass
class TikTokUser:
    """
    表示单个 TikTok 用户身份及其凭证。

    所有凭证通过 crypto 模块加密存储。
    """

    username: str
    cookies: str  # 加密的 Cookie 字符串
    session_id: str | None = None  # 加密的会话 ID
    refresh_token: str | None = None  # 加密的刷新令牌
    device_id: str = ""
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    extra_headers: dict[str, str] = field(default_factory=dict)
    status: UserStatus = UserStatus.ACTIVE
    requests_this_minute: int = 0
    minute_start: float = field(default_factory=time.time)
    max_requests_per_minute: int = 30

    def can_request(self) -> bool:
        """检查该用户是否可以在速率限制下发起请求。"""
        now = time.time()
        if now - self.minute_start >= 60:
            # 为新的一分钟窗口重置计数器
            self.requests_this_minute = 0
            self.minute_start = now
            self.status = UserStatus.ACTIVE
        return self.requests_this_minute < self.max_requests_per_minute

    def record_request(self) -> None:
        """请求完成后递增请求计数器。"""
        self.requests_this_minute += 1
        if self.requests_this_minute >= self.max_requests_per_minute:
            self.status = UserStatus.RATE_LIMITED

    def mark_expired(self) -> None:
        """将凭证标记为已过期（例如 401 响应）。"""
        self.status = UserStatus.EXPIRED

    def mark_banned(self) -> None:
        """标记为已封禁（例如 403 / 账户被屏蔽）。"""
        self.status = UserStatus.BANNED


class UserPool:
    """
    线程安全的用户凭证池，支持随机选择和
    在速率限制/过期时自动回退。
    """

    def __init__(self):
        self._users: dict[str, TikTokUser] = {}
        self._reserve: list[TikTokUser] = []

    # ── Management ─────────────────────────────────────────────

    def add_user(self, user: TikTokUser) -> None:
        self._users[user.username] = user

    def remove_user(self, username: str) -> bool:
        return self._users.pop(username, None) is not None

    def get_user(self, username: str) -> TikTokUser | None:
        return self._users.get(username)

    def list_users(self) -> list[dict]:
        return [
            {
                "username": u.username,
                "status": u.status.value,
                "requests_this_minute": u.requests_this_minute,
                "max_requests_per_minute": u.max_requests_per_minute,
                "device_id": u.device_id,
                "has_cookies": bool(u.cookies),
                "has_session_id": bool(u.session_id),
                "has_refresh_token": bool(u.refresh_token),
            }
            for u in self._users.values()
        ]

    def update_user(self, username: str, **kwargs) -> TikTokUser | None:
        """更新用户的可选字段。返回更新后的用户或 None。"""
        user = self._users.get(username)
        if not user:
            return None
        for key, value in kwargs.items():
            if hasattr(user, key) and value is not None:
                setattr(user, key, value)
        return user

    def add_reserve(self, user: TikTokUser) -> None:
        self._reserve.append(user)

    # ── Selection ──────────────────────────────────────────────

    def acquire(self) -> TikTokUser | None:
        """
        随机选择一个可以发起请求的 ACTIVE 用户。
        如果没有可用活跃用户，则回退到备用池。
        """
        active = [
            u
            for u in self._users.values()
            if u.status == UserStatus.ACTIVE and u.can_request()
        ]
        if active:
            chosen = random.choice(active)
            chosen.record_request()
            return chosen

        # 尝试备用池
        if self._reserve:
            replenish = self._reserve.pop(0)
            replenish.status = UserStatus.ACTIVE
            self._users[replenish.username] = replenish
            replenish.record_request()
            return replenish

        return None

    def release(self, username: str) -> None:
        """成功请求后调用 — 如果之前被限制则重置速率限制。"""
        user = self._users.get(username)
        if user and user.status == UserStatus.RATE_LIMITED:
            now = time.time()
            if now - user.minute_start >= 60:
                user.requests_this_minute = 0
                user.minute_start = now
                user.status = UserStatus.ACTIVE

    def health_check(self) -> dict:
        """返回池的健康状态摘要。"""
        statuses = {}
        for u in self._users.values():
            statuses[u.status.value] = statuses.get(u.status.value, 0) + 1
        return {
            "total": len(self._users),
            "reserve": len(self._reserve),
            "status_breakdown": statuses,
            "available": sum(
                1 for u in self._users.values() if u.can_request()
            ),
        }


# 全局单例
_user_pool: UserPool | None = None


def get_user_pool() -> UserPool:
    global _user_pool
    if _user_pool is None:
        _user_pool = UserPool()
    return _user_pool
