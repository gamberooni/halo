"""add_notes_to_customers

Revision ID: 2885aa74c3fc
Revises: 917a2f907370
Create Date: 2026-04-28 19:35:43.785215

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "2885aa74c3fc"
down_revision: str | Sequence[str] | None = "917a2f907370"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("customers", sa.Column("notes", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("customers", "notes")
