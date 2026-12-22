"""add role field for user

Revision ID: d04035caff2a
Revises: c8a4e1b0d7f2
Create Date: 2026-12-22 19:08:56.334620

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "d04035caff2a"
down_revision: str | Sequence[str] | None = "c8a4e1b0d7f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
