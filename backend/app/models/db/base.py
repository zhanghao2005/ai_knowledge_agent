"""
SQLAlchemy 声明式基类 + 通用 Mixin。

所有 ORM 模型必须：
1. 继承 Base（来自 SQLAlchemy DeclarativeBase）
2. 可选继承 TimestampMixin（自动添加 created_at / updated_at）

用法：
    class Document(Base, TimestampMixin):
        __tablename__ = "documents"
        ...
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类 — 所有 ORM 模型都继承它"""
    pass


class UUIDMixin:
    """UUID 主键 Mixin"""
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    """自动时间戳 Mixin"""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
