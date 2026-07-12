"""add_gin_trgm_index_on_chunks

Revision ID: f6a7b8c9d0e1
Revises: c3e5a1f8b9d0
Create Date: 2026-07-12 10:00:00.000000

为 document_chunks.content 添加 pg_trgm GIN 索引，加速相似度检索。
"""
from typing import Sequence, Union

from alembic import op

revision: str = 'f6a7b8c9d0e1'
down_revision: Union[str, None] = 'e5f6a7b8c9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_chunks_content_trgm "
        "ON document_chunks USING gin (content gin_trgm_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_chunks_content_trgm")
