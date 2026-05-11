from __future__ import annotations


import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class Outlet(BaseEntityMixin, Base):
    __tablename__ = "outlets"
    __table_args__ = (sa.UniqueConstraint("name", name="uq_outlets_name"),)

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    address: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    phone: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())


class EmployeeOutlet(Base):
    __tablename__ = "employee_outlets"

    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True
    )
    outlet_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id", ondelete="CASCADE"), primary_key=True
    )


class OutletService(Base):
    __tablename__ = "outlet_services"

    outlet_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id", ondelete="CASCADE"), primary_key=True
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
