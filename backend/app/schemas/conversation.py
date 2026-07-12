"""对话相关的 Pydantic Schema。"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.knowledge import Citation


class ConversationCreate(BaseModel):
    title: str | None = Field(None, max_length=500, description="对话标题")
    agent_type: str = Field("retrieval", max_length=100, description="Agent 类型")
    kb_ids: list[UUID] | None = Field(None, description="绑定的知识库范围")


class ConversationResponse(BaseModel):
    id: UUID
    title: str | None
    agent_type: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="用户消息")
    kb_ids: list[UUID] | None = Field(None, description="限定知识库范围")
    top_k: int = Field(5, ge=1, le=20)


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    conversation_id: UUID
    message_id: UUID
    tool_calls: list[dict] | None = Field(None, description="工具调用记录")


class MessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    citations: list | None = None
    token_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailResponse(BaseModel):
    id: UUID
    title: str | None
    agent_type: str
    status: str
    messages: list[MessageResponse]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
