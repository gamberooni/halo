"""add outlet_id to appointments

Revision ID: a3b1c2d3e4f5
Revises: f6e2629f6494
Create Date: 2026-05-01
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "a3b1c2d3e4f5"
down_revision: str | Sequence[str] | None = "f6e2629f6494"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "appointments",
        sa.Column(
            "outlet_id",
            sa.String(),
            sa.ForeignKey("outlets.id"),
            nullable=True,
        ),
    )
    op.create_index("ix_appointments_outlet_id", "appointments", ["outlet_id"])

    # Backfill from employee's outlet assignment (non-overlapping schedules
    # mean each appointment belongs to exactly one outlet)
    op.execute("""
        UPDATE appointments a
        SET outlet_id = eo.outlet_id
        FROM employee_outlets eo
        WHERE a.employee_id = eo.employee_id
          AND a.outlet_id IS NULL
    """)

    # For appointments without an employee, assign the first available outlet
    op.execute("""
        UPDATE appointments
        SET outlet_id = (SELECT id FROM outlets LIMIT 1)
        WHERE outlet_id IS NULL
          AND EXISTS (SELECT 1 FROM outlets LIMIT 1)
    """)

    # Only enforce NOT NULL when rows exist and all are covered
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM appointments)
               AND NOT EXISTS (SELECT 1 FROM appointments WHERE outlet_id IS NULL)
            THEN
                ALTER TABLE appointments ALTER COLUMN outlet_id SET NOT NULL;
            END IF;
        END$$
    """)


def downgrade() -> None:
    op.drop_index("ix_appointments_outlet_id", table_name="appointments")
    op.drop_column("appointments", "outlet_id")
