"""对话管理 API。"""
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, get_db
from app.schemas.conversation import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationDetailResponse,
    ConversationResponse,
)
from app.schemas.response import APIResponse
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations")


@router.post("", response_model=APIResponse[ConversationResponse])
async def create_conversation(
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = ConversationService(db, current_user)
    conv = await svc.create(title=data.title, agent_type=data.agent_type)
    return APIResponse.success(data=conv)


@router.get("", response_model=APIResponse[list[ConversationResponse]])
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = ConversationService(db, current_user)
    convs = await svc.list_all()
    return APIResponse.success(data=convs)


@router.get("/{conv_id}", response_model=APIResponse[ConversationDetailResponse])
async def get_conversation(
    conv_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = ConversationService(db, current_user)
    conv = await svc.get_by_id(conv_id)
    return APIResponse.success(data=conv)


@router.delete("/{conv_id}", response_model=APIResponse)
async def delete_conversation(
    conv_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = ConversationService(db, current_user)
    await svc.delete(conv_id)
    return APIResponse.success(message="已删除")


@router.post("/{conv_id}/chat", response_model=APIResponse[ChatResponse])
async def chat(
    conv_id: UUID,
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = ConversationService(db, current_user)
    result = await svc.chat(
        conv_id=conv_id,
        query=data.query,
        kb_ids=data.kb_ids,
        top_k=data.top_k,
    )
    return APIResponse.success(data=result)


@router.post("/{conv_id}/chat/stream")
async def chat_stream(
    conv_id: UUID,
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = ConversationService(db, current_user)
    return StreamingResponse(
        svc.chat_stream(
            conv_id=conv_id,
            query=data.query,
            kb_ids=data.kb_ids,
            top_k=data.top_k,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
