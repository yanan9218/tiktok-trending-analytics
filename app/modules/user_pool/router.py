"""
用户池管理的 REST API 路由。
"""

from fastapi import APIRouter, HTTPException

from app.modules.user_pool import service
from app.modules.user_pool.schemas import UserCreate, UserUpdate

router = APIRouter(prefix="/api/v1/user-pool", tags=["用户池管理"])


@router.post("/users", summary="添加用户凭证")
async def api_add_user(data: UserCreate):
    return await service.add_user(data)


@router.delete("/users/{username}", summary="删除用户凭证")
async def api_remove_user(username: str):
    return await service.remove_user(username)


@router.get("/users", summary="查询用户列表")
async def api_list_users():
    return await service.list_users()


@router.put("/users/{username}", summary="更新用户凭证")
async def api_update_user(username: str, data: UserUpdate):
    return await service.update_user(username, data)


@router.get("/health", summary="用户池健康状态")
async def api_pool_health():
    return service.get_health()
