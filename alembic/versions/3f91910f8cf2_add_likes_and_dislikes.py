"""add likes and dislikes

Revision ID: 3f91910f8cf2
Revises: 654d45d696fb
Create Date: 2026-12-24 22:23:06.844644

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3f91910f8cf2"
down_revision: str | Sequence[str] | None = "654d45d696fb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "articles",
        sa.Column(
            "dislikes",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    op.drop_column("articles", "dislikes")
