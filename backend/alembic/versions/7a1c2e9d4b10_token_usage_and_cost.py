"""token usage and cost

Revision ID: 7a1c2e9d4b10
Revises: 419a5307b171
Create Date: 2026-12-22

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "7a1c2e9d4b10"
down_revision: str | None = "419a5307b171"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("decisions", sa.Column("token_usage", sa.JSON(), nullable=True))
    op.add_column("decisions", sa.Column("cost_usd", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("decisions", "cost_usd")
    op.drop_column("decisions", "token_usage")
