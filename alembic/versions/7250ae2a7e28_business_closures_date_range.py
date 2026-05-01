"""business_closures: date → from_date / to_date date range

Revision ID: 7250ae2a7e28
Revises: 9433c68bf3a5
Create Date: 2026-04-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "7250ae2a7e28"
down_revision: str | Sequence[str] | None = "9433c68bf3a5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "business_closures",
        sa.Column("from_date", sa.Date(), nullable=True, server_default=sa.text("'1970-01-01'")),
    )
    op.add_column(
        "business_closures",
        sa.Column("to_date", sa.Date(), nullable=True, server_default=sa.text("'1970-01-01'")),
    )

    op.execute("UPDATE business_closures SET from_date = date, to_date = date")

    op.alter_column("business_closures", "from_date", server_default=None, nullable=False)
    op.alter_column("business_closures", "to_date", server_default=None, nullable=False)

    op.drop_constraint("uq_business_closures_outlet_date", "business_closures", type_="unique")
    op.drop_column("business_closures", "date")


def downgrade() -> None:
    op.add_column(
        "business_closures",
        sa.Column("date", sa.Date(), nullable=True, server_default=sa.text("'1970-01-01'")),
    )

    op.execute("UPDATE business_closures SET date = from_date")

    op.alter_column("business_closures", "date", server_default=None, nullable=False)

    op.create_unique_constraint(
        "uq_business_closures_outlet_date", "business_closures", ["outlet_id", "date"]
    )
    op.drop_column("business_closures", "to_date")
    op.drop_column("business_closures", "from_date")
