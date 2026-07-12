"""知识库 CRUD API。"""
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, get_db
from app.schemas.knowledge import (
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
)
from app.schemas.response import APIResponse
from app.services.knowledge_service import KnowledgeBaseService

router = APIRouter(prefix="/knowledge-bases")


@router.post("", response_model=APIResponse[KnowledgeBaseResponse], status_code=201)
async def create_kb(
    data: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = KnowledgeBaseService(db, current_user)
    kb = await service.create(data)
    return APIResponse.success(data=kb)


@router.get("", response_model=APIResponse[list[KnowledgeBaseResponse]])
async def list_kb(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = KnowledgeBaseService(db, current_user)
    kbs = await service.list_all()
    return APIResponse.success(data=kbs)


@router.get("/{kb_id}", response_model=APIResponse[KnowledgeBaseResponse])
async def get_kb(
    kb_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = KnowledgeBaseService(db, current_user)
    kb = await service.get_by_id(kb_id)
    return APIResponse.success(data=kb)


@router.put("/{kb_id}", response_model=APIResponse[KnowledgeBaseResponse])
async def update_kb(
    kb_id: UUID,
    data: KnowledgeBaseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = KnowledgeBaseService(db, current_user)
    kb = await service.update(kb_id, data)
    return APIResponse.success(data=kb)


@router.delete("/{kb_id}", response_model=APIResponse[None])
async def delete_kb(
    kb_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = KnowledgeBaseService(db, current_user)
    await service.delete(kb_id)
    return APIResponse.success(message="已删除")
