from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from booking_agent.domain.availability.models import (
    AvailabilityRule,
    EmployeeSchedule,
    AvailabilityOverride,
    CalendarBlock,
    TimeSlot,
)


class AvailabilityRuleCreate(BaseModel):
    day_of_week: Annotated[int, Field(ge=0, le=6)]
    start_time: Annotated[str, Field(pattern=r"^\d{2}:\d{2}$")]
    end_time: Annotated[str, Field(pattern=r"^\d{2}:\d{2}$")]
    employee_id: str | None = None
    service_ids: list[str] = []

    @model_validator(mode="after")
    def end_after_start(self) -> AvailabilityRuleCreate:
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AvailabilityRuleOut(BaseModel):
    id: str
    day_of_week: int
    start_time: str
    end_time: str
    employee_id: str | None
    service_ids: list[str]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, rule: AvailabilityRule) -> AvailabilityRuleOut:
        return cls(
            id=rule.id,
            day_of_week=rule.day_of_week,
            start_time=rule.start_time,
            end_time=rule.end_time,
            employee_id=rule.employee_id,
            service_ids=rule.service_ids,
            created_at=rule.created_at,
            updated_at=rule.updated_at,
        )


class SlotOut(BaseModel):
    start: datetime
    end: datetime

    @classmethod
    def from_domain(cls, slot: TimeSlot) -> SlotOut:
        return cls(start=slot.start, end=slot.end)


class ScheduleCreate(BaseModel):
    employee_id: str
    date: date
    start_time: Annotated[str, Field(pattern=r"^\d{2}:\d{2}$")]
    end_time: Annotated[str, Field(pattern=r"^\d{2}:\d{2}$")]
    service_ids: list[str] = []
    notes: str | None = None

    @model_validator(mode="after")
    def end_after_start(self) -> ScheduleCreate:
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class ScheduleOut(BaseModel):
    id: str
    employee_id: str
    date: date
    start_time: str
    end_time: str
    service_ids: list[str]
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, schedule: EmployeeSchedule) -> ScheduleOut:
        return cls(
            id=schedule.id,
            employee_id=schedule.employee_id,
            date=schedule.date,
            start_time=schedule.start_time,
            end_time=schedule.end_time,
            service_ids=schedule.service_ids,
            notes=schedule.notes,
            created_at=schedule.created_at,
            updated_at=schedule.updated_at,
        )


class OverrideCreate(BaseModel):
    employee_id: str
    date: date
    is_day_off: bool = False
    start_time: Annotated[str | None, Field(pattern=r"^\d{2}:\d{2}$", default=None)] = None
    end_time: Annotated[str | None, Field(pattern=r"^\d{2}:\d{2}$", default=None)] = None
    notes: str | None = None

    @model_validator(mode="after")
    def times_required_for_partial(self) -> OverrideCreate:
        if not self.is_day_off:
            if not self.start_time or not self.end_time:
                raise ValueError("start_time and end_time are required when is_day_off=False")
            if self.end_time <= self.start_time:
                raise ValueError("end_time must be after start_time")
        return self


class OverrideOut(BaseModel):
    id: str
    employee_id: str
    date: date
    is_day_off: bool
    start_time: str | None
    end_time: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, override: AvailabilityOverride) -> OverrideOut:
        return cls(
            id=override.id,
            employee_id=override.employee_id,
            date=override.date,
            is_day_off=override.is_day_off,
            start_time=override.start_time,
            end_time=override.end_time,
            notes=override.notes,
            created_at=override.created_at,
            updated_at=override.updated_at,
        )


class CalendarBlockOut(BaseModel):
    employee_id: str
    employee_name: str | None = None
    date: date
    start_time: str
    end_time: str
    type: Literal["schedule", "rule", "override", "leave", "closure"]
    is_day_off: bool = False
    notes: str | None = None
    schedule_id: str | None = None
    override_id: str | None = None
    leave_id: str | None = None
    closure_id: str | None = None

    @classmethod
    def from_domain(cls, block: CalendarBlock) -> CalendarBlockOut:
        return cls(
            employee_id=block.employee_id,
            employee_name=block.employee_name,
            date=block.date,
            start_time=block.start_time,
            end_time=block.end_time,
            type=block.type,
            is_day_off=block.is_day_off,
            notes=block.notes,
            schedule_id=block.schedule_id,
            override_id=block.override_id,
            leave_id=block.leave_id,
            closure_id=block.closure_id,
        )


class CalendarQuery(BaseModel):
    from_date: Annotated[date, Field(alias="from")]
    to_date: Annotated[date, Field(alias="to")]
    employee_id: str | None = None

    @model_validator(mode="after")
    def validate_range(self) -> CalendarQuery:
        if self.to_date < self.from_date:
            raise ValueError("to_date must be on or after from_date")
        delta = (self.to_date - self.from_date).days
        if delta > 42:
            raise ValueError("Calendar range must not exceed 42 days")
        return self
