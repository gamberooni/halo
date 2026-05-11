from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class Employee(BaseEntityMixin, Base):
    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    email: Mapped[str] = mapped_column(sa.String, nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
    user_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class EmployeeService(Base):
    __tablename__ = "employee_services"

    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )
