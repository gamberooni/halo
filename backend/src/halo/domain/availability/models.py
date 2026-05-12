from __future__ import annotations

from datetime import date, datetime, UTC
from typing import TYPE_CHECKING, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from halo.exceptions import BadRequestError

if TYPE_CHECKING:
    from halo.infrastructure.orm import AvailabilityRule as AvailabilityRuleORM
    from halo.infrastructure.orm import EmployeeSchedule as EmployeeScheduleORM
    from halo.infrastructure.orm import AvailabilityOverride as AvailabilityOverrideORM


class AvailabilityRule(BaseModel):
    id: str
    day_of_week: int
    start_time: str
    end_time: str
    employee_id: str | None = None
    service_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        day_of_week: int,
        start_time: str,
        end_time: str,
        employee_id: str | None = None,
        service_ids: list[str] | None = None,
    ) -> AvailabilityRule:
        return cls(
            id=str(uuid4()),
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            employee_id=employee_id,
            service_ids=service_ids or [],
        )

    def to_orm(self) -> AvailabilityRuleORM:
        from halo.infrastructure.orm import (
            AvailabilityRule as AvailabilityRuleORM,
        )

        return AvailabilityRuleORM(
            id=self.id,
            day_of_week=self.day_of_week,
            start_time=self.start_time,
            end_time=self.end_time,
            employee_id=self.employee_id,
        )


class TimeSlot(BaseModel):
    start: datetime
    end: datetime


class EmployeeSchedule(BaseModel):
    id: str
    employee_id: str
    date: date
    start_time: str
    end_time: str
    service_ids: list[str] = Field(default_factory=list)
    notes: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        employee_id: str,
        date: date,
        start_time: str,
        end_time: str,
        service_ids: list[str] | None = None,
        notes: str | None = None,
    ) -> EmployeeSchedule:
        if end_time <= start_time:
            raise BadRequestError("end_time must be after start_time")
        return cls(
            id=str(uuid4()),
            employee_id=employee_id,
            date=date,
            start_time=start_time,
            end_time=end_time,
            service_ids=service_ids or [],
            notes=notes,
        )

    def to_orm(self) -> EmployeeScheduleORM:
        from halo.infrastructure.orm import (
            EmployeeSchedule as EmployeeScheduleORM,
        )

        return EmployeeScheduleORM(
            id=self.id,
            employee_id=self.employee_id,
            date=self.date,
            start_time=self.start_time,
            end_time=self.end_time,
            notes=self.notes,
        )


class AvailabilityOverride(BaseModel):
    id: str
    employee_id: str
    date: date
    is_day_off: bool = False
    start_time: str | None = None
    end_time: str | None = None
    notes: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        employee_id: str,
        date: date,
        is_day_off: bool = False,
        start_time: str | None = None,
        end_time: str | None = None,
        notes: str | None = None,
    ) -> AvailabilityOverride:
        if not is_day_off:
            if not start_time or not end_time:
                raise BadRequestError("start_time and end_time are required when is_day_off=False")
            if end_time <= start_time:
                raise BadRequestError("end_time must be after start_time")
        return cls(
            id=str(uuid4()),
            employee_id=employee_id,
            date=date,
            is_day_off=is_day_off,
            start_time=start_time,
            end_time=end_time,
            notes=notes,
        )

    def to_orm(self) -> AvailabilityOverrideORM:
        from halo.infrastructure.orm import (
            AvailabilityOverride as AvailabilityOverrideORM,
        )

        return AvailabilityOverrideORM(
            id=self.id,
            employee_id=self.employee_id,
            date=self.date,
            is_day_off=self.is_day_off,
            start_time=self.start_time,
            end_time=self.end_time,
            notes=self.notes,
        )


CalendarBlockType = Literal["schedule", "rule", "override", "leave", "closure"]


class CalendarBlock(BaseModel):
    employee_id: str
    employee_name: str | None = None
    date: date
    start_time: str
    end_time: str
    type: CalendarBlockType
    is_day_off: bool = False
    notes: str | None = None
    schedule_id: str | None = None
    override_id: str | None = None
    leave_id: str | None = None
    closure_id: str | None = None
