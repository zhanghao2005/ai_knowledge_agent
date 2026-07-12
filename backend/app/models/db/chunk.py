"""
文档分块 + 向量存储的 ORM 模型。

pgvector 的 vector 类型用于存储 OpenAI embedding。
"""
from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.db.base import Base, UUIDMixin


class DocumentChunk(Base, UUIDMixin):
    __tablename__ = "document_chunks"

    document_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE")
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # DashScope text-embedding-v2 维度 = 1536
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1536))
    token_count: Mapped[int] = mapped_column(Integer, default=0)
    extra_meta: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now())

    document = relationship("Document", back_populates="chunks")


# pgvector IVFFlat 索引 — 加速向量检索
Index(
    "ix_chunks_embedding",
    DocumentChunk.__table__.c.embedding,
    postgresql_using="ivfflat",
    postgresql_with={"lists": "100"},
    postgresql_ops={"embedding": "vector_cosine_ops"},
)
