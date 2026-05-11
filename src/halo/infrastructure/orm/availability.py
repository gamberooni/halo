from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class AvailabilityRule(BaseEntityMixin, Base):
    __tablename__ = "availability_rules"
    __table_args__ = (
        sa.UniqueConstraint(
            "employee_id",
            "day_of_week",
            "start_time",
            "end_time",
            name="uq_availability_rules_employee_day_slot",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    day_of_week: Mapped[int] = mapped_column(
        sa.Integer,
        sa.CheckConstraint("day_of_week >= 0 AND day_of_week <= 6"),
        nullable=False,
    )
    start_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    end_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    employee_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("employees.id"), nullable=True
    )


class AvailabilityRuleService(Base):
    __tablename__ = "availability_rule_services"

    rule_id: Mapped[str] = mapped_column(
        sa.String,
        sa.ForeignKey("availability_rules.id", ondelete="CASCADE"),
        primary_key=True,
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )


class EmployeeSchedule(BaseEntityMixin, Base):
    __tablename__ = "employee_schedules"
    __table_args__ = (
        sa.UniqueConstraint(
            "employee_id",
            "date",
            "start_time",
            "end_time",
            name="uq_employee_schedules_employee_date_slot",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[sa.DateTime] = mapped_column(sa.Date, nullable=False)
    start_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    end_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    notes: Mapped[str | None] = mapped_column(sa.String, nullable=True)


class EmployeeScheduleService(Base):
    __tablename__ = "employee_schedule_services"

    schedule_id: Mapped[str] = mapped_column(
        sa.String,
        sa.ForeignKey("employee_schedules.id", ondelete="CASCADE"),
        primary_key=True,
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )


class AvailabilityOverride(BaseEntityMixin, Base):
    __tablename__ = "availability_overrides"
    __table_args__ = (
        sa.UniqueConstraint(
            "employee_id",
            "date",
            name="uq_availability_overrides_employee_date",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[sa.DateTime] = mapped_column(sa.Date, nullable=False)
    is_day_off: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.false())
    start_time: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    end_time: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    notes: Mapped[str | None] = mapped_column(sa.String, nullable=True)
