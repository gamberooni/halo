from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class Appointment(BaseEntityMixin, Base):
    __tablename__ = "appointments"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    title: Mapped[str] = mapped_column(sa.String, nullable=False)
    description: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    start_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="confirmed")
    employee_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("employees.id"), nullable=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("customers.id"), nullable=True
    )
    service_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="SET NULL"), nullable=True
    )
    reminder_sent: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.false()
    )
    outlet_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id"), nullable=True
    )
