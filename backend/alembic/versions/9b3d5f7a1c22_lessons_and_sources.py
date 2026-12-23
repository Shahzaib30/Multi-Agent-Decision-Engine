"""lessons and sources

Revision ID: 9b3d5f7a1c22
Revises: 7a1c2e9d4b10
Create Date: 2026-12-23

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "9b3d5f7a1c22"
down_revision: str | None = "7a1c2e9d4b10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("decisions", sa.Column("lessons", sa.JSON(), nullable=True))
    op.add_column("decisions", sa.Column("sources", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("decisions", "sources")
    op.drop_column("decisions", "lessons")
