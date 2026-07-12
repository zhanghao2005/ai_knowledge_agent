"""Agent 配置相关的 Pydantic Schema。"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AgentConfigCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Agent 名称")
    agent_type: str = Field(
        ..., max_length=100, description="Agent 类型: retrieval / chat / workflow"
    )
    model: str = Field("qwen3.7-max", max_length=100)
    system_prompt: str | None = Field(None, description="系统提示词")
    tools: list[str] = Field(default_factory=list, description="启用的工具列表")
    config: dict = Field(default_factory=dict, description="额外配置")
    is_active: bool = Field(True)


class AgentConfigUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    model: str | None = Field(None, max_length=100)
    system_prompt: str | None = None
    tools: list[str] | None = None
    config: dict | None = None
    is_active: bool | None = None


class AgentConfigResponse(BaseModel):
    id: UUID
    name: str
    agent_type: str
    model: str
    system_prompt: str | None
    tools: list
    config: dict
    is_active: bool
    department_id: UUID | None = None
    user_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
