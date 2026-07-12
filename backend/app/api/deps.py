"""全局 API 依赖注入。

- get_db: 数据库会话
- get_current_user: 从请求中解析当前用户身份
- require_role: 角色权限校验工厂
"""
from dataclasses import dataclass, field
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.permissions import Role


@dataclass
class CurrentUser:
    """当前请求的用户上下文。"""
    id: UUID | None = None
    username: str = ""
    email: str = ""
    role: str = Role.VIEWER.value
    company_id: UUID | None = None
    department_id: UUID | None = None
    is_authenticated: bool = False


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """从 request.state 解析当前用户。

    JWT 用户从数据库加载完整信息；API Key 用户生成匿名上下文。
    """
    auth_method = getattr(request.state, "auth_method", None)

    if auth_method == "jwt":
        return await _load_jwt_user(request, db)

    if auth_method == "api_key":
        return CurrentUser(
            role=Role.ADMIN.value,
            is_authenticated=False,
        )

    raise UnauthorizedException(message="未认证：请提供有效的 JWT Token 或 API Key")


async def _load_jwt_user(request: Request, db: AsyncSession) -> CurrentUser:
    """从 JWT payload 加载完整用户信息。"""
    from app.models.db.user import User

    payload: dict = getattr(request.state, "token_payload", {})
    user_id_str = payload.get("sub", "")
    user_role = payload.get("role", Role.VIEWER.value)

    try:
        user_id = UUID(user_id_str)
    except (ValueError, TypeError):
        raise UnauthorizedException(message="Token 中的用户标识无效")

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar()

    if user is None:
        raise UnauthorizedException(message="用户不存在或已被删除")

    if not user.is_active:
        raise UnauthorizedException(message="账号已被禁用")

    return CurrentUser(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        company_id=user.company_id,
        department_id=user.department_id,
        is_authenticated=True,
    )


def require_role(*roles: str):
    """角色权限校验依赖工厂。

    用法:
        @router.post("/kb")
        async def create_kb(
            current_user: CurrentUser = Depends(require_role("admin", "editor")),
        ):
            ...
    """
    async def _check(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in roles:
            raise ForbiddenException(
                message=f"角色 '{current_user.role}' 无权执行此操作，需要: {', '.join(roles)}"
            )
        return current_user

    return _check


__all__ = ["get_db", "get_current_user", "require_role", "CurrentUser"]
