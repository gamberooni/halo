"""create outlet_services join table

Revision ID: 994ab4d854a0
Revises: 7250ae2a7e28
Create Date: 2026-04-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "994ab4d854a0"
down_revision: str | Sequence[str] | None = "7250ae2a7e28"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "outlet_services",
        sa.Column("outlet_id", sa.String(), nullable=False),
        sa.Column("service_id", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["outlet_id"], ["outlets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["service_id"], ["services.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("outlet_id", "service_id"),
    )


def downgrade() -> None:
    op.drop_table("outlet_services")
