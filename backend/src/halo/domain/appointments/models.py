from __future__ import annotations

from datetime import datetime, UTC
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from halo.infrastructure.orm import Appointment as AppointmentORM


class AppointmentStatus(StrEnum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    PENDING_CONFIRMATION = "pending_confirmation"


class Appointment(BaseModel):
    id: str
    title: str
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus = AppointmentStatus.CONFIRMED
    description: str | None = None
    employee_id: str | None = None
    customer_id: str | None = None
    service_id: str | None = None
    outlet_id: str | None = None
    reminder_sent: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: str | None = None,
        employee_id: str | None = None,
        customer_id: str | None = None,
        service_id: str | None = None,
        outlet_id: str | None = None,
    ) -> Appointment:
        return cls(
            id=str(uuid4()),
            title=title,
            start_time=start_time,
            end_time=end_time,
            description=description,
            employee_id=employee_id,
            customer_id=customer_id,
            service_id=service_id,
            outlet_id=outlet_id,
        )

    def to_orm(self) -> AppointmentORM:
        from halo.infrastructure.orm import Appointment as AppointmentORM

        return AppointmentORM(
            id=self.id,
            title=self.title,
            description=self.description,
            start_time=self.start_time,
            end_time=self.end_time,
            status=self.status,
            employee_id=self.employee_id,
            customer_id=self.customer_id,
            service_id=self.service_id,
            outlet_id=self.outlet_id,
            reminder_sent=self.reminder_sent,
        )


class AppointmentConflict(BaseModel):
    """Represents a scheduling conflict between two appointments."""

    conflicting_appointment: Appointment
    message: str
