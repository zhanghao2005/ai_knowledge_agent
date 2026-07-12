"""add_pg_trgm

Revision ID: c3e5a1f8b9d0
Revises: b44362b48db7
Create Date: 2026-06-24 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = 'c3e5a1f8b9d0'
down_revision: Union[str, None] = 'b44362b48db7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
