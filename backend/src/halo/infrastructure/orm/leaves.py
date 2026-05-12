from __future__ import annotations

from datetime import date

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class EmployeeLeave(BaseEntityMixin, Base):
    __tablename__ = "employee_leaves"
    __table_args__ = (
        sa.CheckConstraint(
            "to_date >= from_date",
            name="ck_employee_leaves_to_date_gte_from_date",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    from_date: Mapped[date] = mapped_column(sa.Date, nullable=False)
    to_date: Mapped[date] = mapped_column(sa.Date, nullable=False)
    leave_type: Mapped[str] = mapped_column(sa.String, nullable=False)
    notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
