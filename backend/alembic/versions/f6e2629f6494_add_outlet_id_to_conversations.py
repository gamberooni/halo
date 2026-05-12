"""add outlet_id to conversations

Revision ID: f6e2629f6494
Revises: 994ab4d854a0
Create Date: 2026-05-01
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "f6e2629f6494"
down_revision: str | Sequence[str] | None = "994ab4d854a0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "conversations",
        sa.Column(
            "outlet_id",
            sa.String(),
            sa.ForeignKey("outlets.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_conversations_outlet_id", "conversations", ["outlet_id"])

    # Backfill: assign outlet from the employee's primary outlet on the
    # customer's most recent confirmed appointment
    op.execute("""
        UPDATE conversations c
        SET outlet_id = (
            SELECT eo.outlet_id
            FROM appointments a
            JOIN employee_outlets eo ON eo.employee_id = a.employee_id
            WHERE a.customer_id = c.customer_id
              AND a.status = 'confirmed'
            ORDER BY a.start_time DESC
            LIMIT 1
        )
        WHERE c.outlet_id IS NULL
    """)


def downgrade() -> None:
    op.drop_index("ix_conversations_outlet_id", table_name="conversations")
    op.drop_column("conversations", "outlet_id")
