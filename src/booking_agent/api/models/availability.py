from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, model_validator

from booking_agent.domain.availability.models import AvailabilityRule, TimeSlot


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
