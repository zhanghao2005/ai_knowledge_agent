"""
知识库相关的 Pydantic Schema — 请求/响应数据校验。
"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


# ── 创建知识库 ──
class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="知识库名称")
    description: str | None = Field(None, description="描述")
    embedding_model: str = Field("text-embedding-3-small", description="向量化模型")
    chunk_size: int = Field(1000, ge=100, le=8000, description="分块大小")
    chunk_overlap: int = Field(200, ge=0, le=1000, description="分块重叠")


# ── 更新知识库 ──
class KnowledgeBaseUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    embedding_model: str | None = None
    chunk_size: int | None = Field(None, ge=100, le=8000)
    chunk_overlap: int | None = Field(None, ge=0, le=1000)


# ── 返回知识库 ──
class KnowledgeBaseResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    department_id: UUID | None = None
    user_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── 知识检索 ──
class Citation(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    content: str
    score: float


class ChatMessage(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="用户问题")
    kb_ids: list[UUID] | None = Field(None, description="限定知识库范围")
    top_k: int = Field(5, ge=1, le=20, description="检索数量")
    history: list[ChatMessage] | None = Field(None, description="对话历史")


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    citation_text: str = ""  # 格式化后的引用文本，Dify 直接读取
    tokens_used: int
