"""Agent 配置的 ORM 模型。"""
import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.db.base import Base, TimestampMixin, UUIDMixin


class AgentConfig(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "agent_configs"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    agent_type: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), default="gpt-4o")
    system_prompt: Mapped[str | None] = mapped_column(Text)
    tools: Mapped[list] = mapped_column(JSONB, default=list)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, default=None, index=True
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True, default=None, index=True,
    )
