"""
文档相关的 Pydantic Schema — 请求/响应数据校验。
"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: UUID
    kb_id: UUID
    title: str
    file_type: str
    file_path: str | None
    source_url: str | None
    status: str
    chunk_count: int
    token_count: int
    extra_meta: dict
    department_id: UUID | None = None
    user_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
