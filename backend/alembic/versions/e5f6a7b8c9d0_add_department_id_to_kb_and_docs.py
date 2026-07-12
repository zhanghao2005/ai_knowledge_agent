"""add_department_id_to_kb_and_docs

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-06-29 12:00:00.000000

为知识库和文档表添加 department_id 字段，实现部门级数据隔离。
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'e5f6a7b8c9d0'
down_revision: Union[str, None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('knowledge_bases',
        sa.Column('department_id', sa.UUID(), nullable=True)
    )
    op.create_index('ix_kb_department', 'knowledge_bases', ['department_id'])
    op.create_foreign_key(
        'fk_kb_department', 'knowledge_bases', 'departments',
        ['department_id'], ['id'], ondelete='SET NULL'
    )

    op.add_column('documents',
        sa.Column('department_id', sa.UUID(), nullable=True)
    )
    op.create_index('ix_doc_department', 'documents', ['department_id'])
    op.create_foreign_key(
        'fk_doc_department', 'documents', 'departments',
        ['department_id'], ['id'], ondelete='SET NULL'
    )


def downgrade() -> None:
    op.drop_constraint('fk_doc_department', 'documents', type_='foreignkey')
    op.drop_index('ix_doc_department', table_name='documents')
    op.drop_column('documents', 'department_id')

    op.drop_constraint('fk_kb_department', 'knowledge_bases', type_='foreignkey')
    op.drop_index('ix_kb_department', table_name='knowledge_bases')
    op.drop_column('knowledge_bases', 'department_id')
