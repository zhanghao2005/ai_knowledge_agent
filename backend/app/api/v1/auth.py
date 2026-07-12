"""认证 API — 注册、登录、Token 刷新、当前用户。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, get_db
from app.models.db.user import Company, Department
from app.schemas.auth import TokenRefresh, TokenResponse, UserLogin, UserRegister, UserResponse
from app.schemas.response import APIResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth")


@router.post("/register", response_model=APIResponse[UserResponse], status_code=201)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    """注册新用户（公开接口）。"""
    svc = AuthService(db)
    user = await svc.register(data)
    return APIResponse.success(data=user, message="注册成功")


@router.post("/login", response_model=APIResponse[TokenResponse])
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """用户登录，返回 JWT Token 对。"""
    svc = AuthService(db)
    result = await svc.login(data.username, data.password)
    return APIResponse.success(data=result)


@router.post("/refresh", response_model=APIResponse[TokenResponse])
async def refresh(data: TokenRefresh, db: AsyncSession = Depends(get_db)):
    """使用 Refresh Token 换取新的 Access Token。"""
    svc = AuthService(db)
    result = await svc.refresh_token(data.refresh_token)
    return APIResponse.success(data=result)


@router.get("/departments", response_model=APIResponse[list[dict]])
async def list_departments_public(
    company_code: str = Query(..., description="公司代码"),
    db: AsyncSession = Depends(get_db),
):
    """公开接口：根据公司代码查询部门列表（供注册时选择部门使用）。"""
    result = await db.execute(
        select(Company).where(Company.code == company_code)
    )
    company = result.scalar()
    if company is None:
        return APIResponse.success(data=[])

    result = await db.execute(
        select(Department)
        .where(Department.company_id == company.id)
        .order_by(Department.created_at.asc())
    )
    departments = result.scalars().all()
    return APIResponse.success(data=[
        {"id": str(d.id), "name": d.name}
        for d in departments
    ])


@router.get("/me", response_model=APIResponse[UserResponse])
async def me(current_user: CurrentUser = Depends(get_current_user)):
    """获取当前登录用户信息。"""
    return APIResponse.success(data=current_user)
