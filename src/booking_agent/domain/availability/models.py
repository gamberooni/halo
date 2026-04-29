from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import AvailabilityRule as AvailabilityRuleORM


class AvailabilityRule(BaseModel):
    id: str
    day_of_week: int
    start_time: str
    end_time: str
    employee_id: str | None = None
    service_ids: list[str] = []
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
        from booking_agent.infrastructure.orm import (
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
