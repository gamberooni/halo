"""change business_closures from_date/to_date to datetime with time

Revision ID: b4c5d6e7f8a9
Revises: a3b1c2d3e4f5
Create Date: 2026-05-01
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "b4c5d6e7f8a9"
down_revision: str | Sequence[str] | None = "a3b1c2d3e4f5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Rename old columns, add new datetime columns, backfill, drop old
    op.add_column(
        "business_closures",
        sa.Column("from_datetime", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "business_closures",
        sa.Column("to_datetime", sa.DateTime(timezone=True), nullable=True),
    )

    # Backfill: convert existing date values to start-of-day / end-of-day UTC datetimes
    op.execute("""
        UPDATE business_closures
        SET from_datetime = (from_date::timestamp AT TIME ZONE 'UTC'),
            to_datetime   = (
               (to_date + INTERVAL '1 day')::timestamp AT TIME ZONE 'UTC' - INTERVAL '1 second'
            )
    """)

    op.alter_column("business_closures", "from_datetime", nullable=False)
    op.alter_column("business_closures", "to_datetime", nullable=False)

    op.drop_column("business_closures", "from_date")
    op.drop_column("business_closures", "to_date")


def downgrade() -> None:
    op.add_column(
        "business_closures",
        sa.Column("from_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "business_closures",
        sa.Column("to_date", sa.Date(), nullable=True),
    )

    op.execute("""
        UPDATE business_closures
        SET from_date = from_datetime::date,
            to_date   = to_datetime::date
    """)

    op.alter_column("business_closures", "from_date", nullable=False)
    op.alter_column("business_closures", "to_date", nullable=False)

    op.drop_column("business_closures", "from_datetime")
    op.drop_column("business_closures", "to_datetime")
