"""add_employee_schedules_and_availability_overrides

Revision ID: 83e7c85a1f2d
Revises: 7d814a9feec7
Create Date: 2026-04-30 10:00:00.000000

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "83e7c85a1f2d"
down_revision: str | Sequence[str] | None = "7d814a9feec7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # employee_schedules
    op.create_table(
        "employee_schedules",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("employee_id", sa.String(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.String(), nullable=False),
        sa.Column("end_time", sa.String(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "employee_id",
            "date",
            "start_time",
            "end_time",
            name="uq_employee_schedules_employee_date_slot",
        ),
    )

    # employee_schedule_services junction
    op.create_table(
        "employee_schedule_services",
        sa.Column("schedule_id", sa.String(), nullable=False),
        sa.Column("service_id", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["schedule_id"], ["employee_schedules.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["service_id"], ["services.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("schedule_id", "service_id"),
    )

    # availability_overrides
    op.create_table(
        "availability_overrides",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("employee_id", sa.String(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column(
            "is_day_off",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("start_time", sa.String(), nullable=True),
        sa.Column("end_time", sa.String(), nullable=True),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employees.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "employee_id",
            "date",
            name="uq_availability_overrides_employee_date",
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("availability_overrides")
    op.drop_table("employee_schedule_services")
    op.drop_table("employee_schedules")
