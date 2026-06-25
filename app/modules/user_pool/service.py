"""
用户池管理的业务逻辑 — 含 MySQL 持久化。
"""

import logging
from sqlalchemy import select, delete
from app.core.database import async_session_factory
from app.models.credential import UserCredential
from app.modules.user_pool.crypto import encrypt_credential, decrypt_credential
from app.modules.user_pool.models import TikTokUser, UserStatus, get_user_pool
from app.modules.user_pool.schemas import UserCreate, UserUpdate

logger = logging.getLogger(__name__)

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


async def load_users_from_db():
    """启动时从数据库加载所有用户到内存池。"""
    pool = get_user_pool()
    async with async_session_factory() as session:
        result = await session.execute(select(UserCredential))
        records = result.scalars().all()
    for rec in records:
        user = TikTokUser(
            username=rec.username,
            cookies=rec.cookies,
            session_id=rec.session_id or None,
            refresh_token=rec.refresh_token or None,
            device_id=rec.device_id or "",
            user_agent=rec.user_agent or DEFAULT_UA,
            max_requests_per_minute=rec.max_requests_per_minute or 30,
        )
        pool.add_user(user)
    if records:
        logger.info("从数据库加载了 %d 个用户到内存池", len(records))


async def add_user(data: UserCreate) -> dict:
    pool = get_user_pool()
    encrypted_cookies = encrypt_credential(data.cookies)
    encrypted_session = encrypt_credential(data.session_id) if data.session_id else ""
    encrypted_token = encrypt_credential(data.refresh_token) if data.refresh_token else ""

    # 保存到数据库
    async with async_session_factory() as session:
        existing = await session.execute(
            select(UserCredential).where(UserCredential.username == data.username)
        )
        if existing.scalar_one_or_none():
            return {"message": f"用户 '{data.username}' 已存在"}

        record = UserCredential(
            username=data.username,
            cookies=encrypted_cookies,
            session_id=encrypted_session,
            refresh_token=encrypted_token,
            device_id=data.device_id,
            user_agent=data.user_agent or DEFAULT_UA,
            max_requests_per_minute=data.max_requests_per_minute,
        )
        session.add(record)
        await session.commit()

    # 添加到内存池
    user = TikTokUser(
        username=data.username,
        cookies=encrypted_cookies,
        session_id=encrypted_session or None,
        refresh_token=encrypted_token or None,
        device_id=data.device_id,
        user_agent=data.user_agent or DEFAULT_UA,
        max_requests_per_minute=data.max_requests_per_minute,
    )
    pool.add_user(user)
    return {"message": f"用户 '{data.username}' 已添加", "username": data.username}


async def remove_user(username: str) -> dict:
    pool = get_user_pool()
    # 从数据库删除
    async with async_session_factory() as session:
        await session.execute(
            delete(UserCredential).where(UserCredential.username == username)
        )
        await session.commit()
    # 从内存池删除
    if pool.remove_user(username):
        return {"message": f"用户 '{username}' 已删除"}
    return {"message": f"用户 '{username}' 不存在"}


async def list_users() -> list[dict]:
    return get_user_pool().list_users()


async def update_user(username: str, data: UserUpdate) -> dict:
    pool = get_user_pool()
    kwargs = {}
    db_updates = {}
    if data.cookies is not None:
        val = encrypt_credential(data.cookies)
        kwargs["cookies"] = val
        db_updates["cookies"] = val
    if data.session_id is not None:
        val = encrypt_credential(data.session_id)
        kwargs["session_id"] = val
        db_updates["session_id"] = val
    if data.refresh_token is not None:
        val = encrypt_credential(data.refresh_token)
        kwargs["refresh_token"] = val
        db_updates["refresh_token"] = val
    if data.device_id is not None:
        kwargs["device_id"] = data.device_id
        db_updates["device_id"] = data.device_id
    if data.user_agent is not None:
        kwargs["user_agent"] = data.user_agent
        db_updates["user_agent"] = data.user_agent
    if data.max_requests_per_minute is not None:
        kwargs["max_requests_per_minute"] = data.max_requests_per_minute
        db_updates["max_requests_per_minute"] = data.max_requests_per_minute

    # 更新数据库
    async with async_session_factory() as session:
        result = await session.execute(
            select(UserCredential).where(UserCredential.username == username)
        )
        record = result.scalar_one_or_none()
        if record:
            for key, val in db_updates.items():
                setattr(record, key, val)
            await session.commit()

    # 更新内存池
    updated = pool.update_user(username, **kwargs)
    if updated:
        return {"message": f"用户 '{username}' 已更新", "username": username}
    return {"message": f"用户 '{username}' 不存在"}


def get_health() -> dict:
    return get_user_pool().health_check()


def acquire_user() -> TikTokUser | None:
    return get_user_pool().acquire()


def release_user(username: str) -> None:
    get_user_pool().release(username)
