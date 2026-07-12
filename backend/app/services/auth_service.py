"""认证业务逻辑层 — 注册、登录、Token 刷新。"""
import logging
from datetime import datetime, timezone
from uuid import UUID

from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import UnauthorizedException, ValidationException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.db.user import Company, Department, User
from app.schemas.auth import TokenResponse, UserRegister, UserResponse

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, data: UserRegister) -> User:
        # 检查用户名唯一性
        stmt = select(User).where(User.username == data.username)
        result = await self.db.execute(stmt)
        if result.scalar():
            raise ValidationException(message=f"用户名已被使用: {data.username}")

        # 验证部门存在
        dept = await self.db.execute(
            select(Department).where(Department.id == data.department_id)
        )
        department = dept.scalar()
        if department is None:
            raise ValidationException(message=f"部门不存在: {data.department_id}")

        # 自动使用小浩公司
        company = await self._get_or_create_company("小浩公司")

        # 邮箱自动生成
        auto_email = f"{data.username}@xiaohao.com"

        # 检查自动生成的邮箱是否冲突
        email_check = await self.db.execute(
            select(User).where(User.email == auto_email)
        )
        if email_check.scalar():
            # 加随机后缀避免冲突
            import uuid
            auto_email = f"{data.username}+{uuid.uuid4().hex[:6]}@xiaohao.com"

        user = User(
            username=data.username,
            email=auto_email,
            hashed_password=hash_password(data.password),
            role="editor",
            company_id=company.id,
            department_id=data.department_id,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        logger.info("用户已注册 | id=%s | username=%s | company=%s | dept=%s",
                     user.id, user.username, company.name, department.name)
        return user

    async def login(self, username: str, password: str) -> TokenResponse:
        user = await self._get_user_by_username(username)
        if user is None:
            raise UnauthorizedException(message="用户名或密码错误")

        if not verify_password(password, user.hashed_password):
            raise UnauthorizedException(message="用户名或密码错误")

        if not user.is_active:
            raise UnauthorizedException(message="账号已被禁用")

        return self._build_token_response(user)

    async def refresh_token(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except JWTError:
            raise UnauthorizedException(message="Refresh Token 无效或已过期")

        if payload.get("type") != "refresh":
            raise UnauthorizedException(message="请使用 Refresh Token 刷新")

        user_id = payload.get("sub")
        if not user_id:
            raise UnauthorizedException(message="Token 缺少用户标识")

        user = await self.get_user_by_id(UUID(user_id))
        if user is None:
            raise UnauthorizedException(message="用户不存在")

        if not user.is_active:
            raise UnauthorizedException(message="账号已被禁用")

        return self._build_token_response(user)

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return await self.db.get(User, user_id)

    async def _get_user_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar()

    async def _get_or_create_company(self, name: str) -> Company:
        # 用名称生成 code（简单 slug 化）
        code = name.lower().replace(" ", "-")
        stmt = select(Company).where(Company.code == code)
        result = await self.db.execute(stmt)
        company = result.scalar()
        if company:
            return company

        company = Company(name=name, code=code)
        self.db.add(company)
        await self.db.flush()
        logger.info("公司已创建 | id=%s | name=%s | code=%s", company.id, company.name, company.code)
        return company

    def _build_token_response(self, user: User) -> TokenResponse:
        access_token = create_access_token(user.id, user.role)
        refresh_token = create_refresh_token(user.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            user=UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                role=user.role,
                is_active=user.is_active,
                company_id=user.company_id,
                department_id=user.department_id,
                created_at=user.created_at,
            ),
        )
