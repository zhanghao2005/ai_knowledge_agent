"""文档管理 API。"""
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, get_db
from app.schemas.document import DocumentResponse
from app.schemas.response import APIResponse
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents")


@router.post("/upload", response_model=APIResponse[DocumentResponse], status_code=201)
async def upload_document(
    kb_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = DocumentService(db, current_user)
    doc = await service.upload(kb_id, file)
    return APIResponse.success(data=doc)


@router.get("", response_model=APIResponse[list[DocumentResponse]])
async def list_documents(
    kb_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = DocumentService(db, current_user)
    docs = await service.list_all(kb_id=kb_id)
    return APIResponse.success(data=docs)


@router.get("/{doc_id}", response_model=APIResponse[DocumentResponse])
async def get_document(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = DocumentService(db, current_user)
    doc = await service.get_by_id(doc_id)
    return APIResponse.success(data=doc)


@router.delete("/{doc_id}", response_model=APIResponse[None])
async def delete_document(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    service = DocumentService(db, current_user)
    await service.delete(doc_id)
    return APIResponse.success(message="已删除")
