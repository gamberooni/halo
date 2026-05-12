"""add_phone_to_outlets

Revision ID: 0cb09320bf33
Revises: b4c5d6e7f8a9
Create Date: 2026-05-07 10:44:26.426668

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0cb09320bf33"
down_revision: str | Sequence[str] | None = "b4c5d6e7f8a9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("outlets", sa.Column("phone", sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("outlets", "phone")
