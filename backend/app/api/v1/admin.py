"""管理员 API — 部门/用户管理、对话查看。"""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, get_current_user, get_db
from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.core.permissions import Role
from app.models.db.conversation import Conversation, Message
from app.models.db.user import Department, User
from app.schemas.response import APIResponse

router = APIRouter(prefix="/admin")


async def _get_default_company_id(db: AsyncSession) -> UUID | None:
    from app.models.db.user import Company
    result = await db.execute(select(Company).limit(1))
    company = result.scalar()
    return company.id if company else None


# ── 部门管理 ──

@router.post("/departments", response_model=APIResponse[dict], status_code=201)
async def create_department(
    name: str,
    parent_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    _require_admin(current_user, "创建部门")

    company_id = await _get_default_company_id(db)
    if company_id is None:
        raise ValidationException(message="系统中尚未创建公司，请联系管理员")

    dept = Department(name=name, company_id=company_id, parent_id=parent_id)
    db.add(dept)
    await db.commit()
    await db.refresh(dept)
    return APIResponse.success(data={"id": str(dept.id), "name": dept.name})


@router.get("/departments", response_model=APIResponse[list[dict]])
async def list_departments(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    _require_admin_or_dept_admin(current_user, "查看部门列表")

    stmt = select(Department).order_by(Department.created_at.desc())
    result = await db.execute(stmt)
    departments = result.scalars().all()
    return APIResponse.success(data=[
        {"id": str(d.id), "name": d.name, "company_id": str(d.company_id), "parent_id": str(d.parent_id) if d.parent_id else None}
        for d in departments
    ])


# ── 权限校验辅助 ──

def _require_admin_or_dept_admin(current_user: CurrentUser, action: str = "执行此操作") -> None:
    """admin 全量放行，department_admin 放行。"""
    if current_user.role not in (Role.ADMIN.value, Role.DEPARTMENT_ADMIN.value):
        from app.core.exceptions import ForbiddenException
        raise ForbiddenException(message=f"仅管理员或部门管理员可{action}")


def _require_admin(current_user: CurrentUser, action: str = "执行此操作") -> None:
    if current_user.role != Role.ADMIN.value:
        from app.core.exceptions import ForbiddenException
        raise ForbiddenException(message=f"仅系统管理员可{action}")


def _user_in_same_dept(current_user: CurrentUser, target_user: User) -> bool:
    """判断目标用户是否与当前用户同部门。"""
    if not current_user.department_id:
        return False
    return target_user.department_id == current_user.department_id


# ── 用户管理 ──

@router.get("/users", response_model=APIResponse[list[dict]])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    _require_admin_or_dept_admin(current_user, "查看用户列表")

    stmt = (
        select(User)
        .options(selectinload(User.department))
        .order_by(User.created_at.desc())
    )
    result = await db.execute(stmt)
    users = result.scalars().all()

    # 部门管理员只返回本部门用户
    if current_user.role == Role.DEPARTMENT_ADMIN.value:
        users = [u for u in users if u.department_id == current_user.department_id]

    return APIResponse.success(data=[
        {
            "id": str(u.id), "username": u.username, "email": u.email,
            "role": u.role, "is_active": u.is_active,
            "company_id": str(u.company_id),
            "department_id": str(u.department_id) if u.department_id else None,
            "department_name": u.department.name if u.department else None,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ])


@router.put("/users/{user_id}/role", response_model=APIResponse[dict])
async def update_user_role(
    user_id: UUID,
    role: str,
    department_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    if current_user.role != Role.ADMIN.value:
        from app.core.exceptions import ForbiddenException
        raise ForbiddenException(message="仅管理员可变更用户角色")

    if role not in {r.value for r in Role}:
        raise ValidationException(message=f"无效角色: {role}")

    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundException(message=f"用户不存在: {user_id}")

    user.role = role
    if department_id is not None:
        dept = await db.get(Department, department_id)
        if dept is None:
            raise NotFoundException(message=f"部门不存在: {department_id}")
        user.department_id = department_id

    await db.commit()
    await db.refresh(user)
    return APIResponse.success(data={
        "id": str(user.id), "username": user.username, "role": user.role,
        "department_id": str(user.department_id) if user.department_id else None,
    })


@router.put("/users/{user_id}/department", response_model=APIResponse[dict])
async def update_user_department(
    user_id: UUID,
    department_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """分配用户到部门（admin 可跨部门，department_admin 仅限本部门内）"""
    _require_admin_or_dept_admin(current_user, "分配用户部门")

    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundException(message=f"用户不存在: {user_id}")

    dept = await db.get(Department, department_id)
    if dept is None:
        raise NotFoundException(message=f"部门不存在: {department_id}")

    # department_admin 只能把用户分配到自己的部门
    if current_user.role == Role.DEPARTMENT_ADMIN.value:
        if department_id != current_user.department_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(message="部门管理员只能将用户分配到本部门")

    user.department_id = department_id
    await db.commit()
    await db.refresh(user)
    return APIResponse.success(data={
        "id": str(user.id), "username": user.username,
        "department_id": str(user.department_id),
    })


@router.put("/users/{user_id}/toggle-active", response_model=APIResponse[dict])
async def toggle_user_active(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """启用/禁用用户。admin 全量，department_admin 仅限本部门用户。"""
    _require_admin_or_dept_admin(current_user, "启停用户")

    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundException(message=f"用户不存在: {user_id}")

    # department_admin 只能操作本部门用户
    if current_user.role == Role.DEPARTMENT_ADMIN.value:
        if not _user_in_same_dept(current_user, user):
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(message="部门管理员只能操作本部门用户")

    user.is_active = not user.is_active
    await db.commit()
    await db.refresh(user)
    return APIResponse.success(data={
        "id": str(user.id), "username": user.username,
        "is_active": user.is_active,
    })


# ── 对话查看（管理员/部门管理员）──

@router.get("/conversations", response_model=APIResponse[list[dict]])
async def list_user_conversations(
    user_id: UUID = Query(..., description="目标用户ID"),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """管理员/部门管理员查看指定用户的对话列表。部门管理员仅可查看本部门用户。"""
    _require_admin_or_dept_admin(current_user, "查看用户对话")

    target_user = await db.get(User, user_id)
    if target_user is None:
        raise NotFoundException(message=f"用户不存在: {user_id}")

    if current_user.role == Role.DEPARTMENT_ADMIN.value:
        if not _user_in_same_dept(current_user, target_user):
            raise ForbiddenException(message="部门管理员只能查看本部门用户的对话")

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    conversations = result.scalars().all()

    return APIResponse.success(data=[
        {
            "id": str(c.id),
            "title": c.title,
            "agent_type": c.agent_type,
            "status": c.status,
            "message_count": len(c.messages) if c.messages else 0,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
        for c in conversations
    ])


@router.get("/conversations/{conv_id}", response_model=APIResponse[dict])
async def get_conversation_detail(
    conv_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """管理员或部门管理员查看对话详情（含消息）。"""
    _require_admin_or_dept_admin(current_user, "查看对话详情")

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conv_id)
    )
    conv = result.scalar()
    if conv is None:
        raise NotFoundException(message=f"对话不存在: {conv_id}")

    # 部门管理员只能查看本部门用户的对话
    if current_user.role == Role.DEPARTMENT_ADMIN.value:
        if conv.user_id:
            conv_owner = await db.get(User, conv.user_id)
            if conv_owner is None or not _user_in_same_dept(current_user, conv_owner):
                raise ForbiddenException(message="部门管理员只能查看本部门用户的对话")
        else:
            raise ForbiddenException(message="部门管理员只能查看本部门用户的对话")

    messages = sorted(conv.messages, key=lambda m: m.created_at) if conv.messages else []

    return APIResponse.success(data={
        "id": str(conv.id),
        "title": conv.title,
        "agent_type": conv.agent_type,
        "status": conv.status,
        "created_at": conv.created_at.isoformat() if conv.created_at else None,
        "updated_at": conv.updated_at.isoformat() if conv.updated_at else None,
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "citations": m.citations,
                "token_count": m.token_count,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ],
    })
