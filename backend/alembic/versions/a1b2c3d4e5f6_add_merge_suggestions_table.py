"""add_merge_suggestions_table

Revision ID: a1b2c3d4e5f6
Revises: d5828fbdbd06
Create Date: 2026-05-08 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "d5828fbdbd06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "merge_suggestions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("customer_id", sa.String(), nullable=False),
        sa.Column("suspected_customer_id", sa.String(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "dismissed_permanently",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["suspected_customer_id"], ["customers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "customer_id", "suspected_customer_id", name="uq_merge_suggestions_pair"
        ),
        sa.CheckConstraint(
            "customer_id <> suspected_customer_id", name="ck_merge_suggestions_no_self"
        ),
    )
    op.create_index("ix_merge_suggestions_customer_id", "merge_suggestions", ["customer_id"])
    op.create_index(
        "ix_merge_suggestions_suspected_customer_id",
        "merge_suggestions",
        ["suspected_customer_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_merge_suggestions_suspected_customer_id", table_name="merge_suggestions")
    op.drop_index("ix_merge_suggestions_customer_id", table_name="merge_suggestions")
    op.drop_table("merge_suggestions")
