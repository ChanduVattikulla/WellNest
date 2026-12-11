"""Enable btree_gist extension for interval exclusion constraints.

Revision ID: 0001_enable_btree_gist
Revises:
Create Date: 2026-12-11 13:25:00

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_enable_btree_gist"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Enable btree_gist extension required for habit schedule/pause exclusion constraints."""
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist;")


def downgrade() -> None:
    """Keep extension intact on downgrade to avoid breaking shared DB objects."""
    pass
