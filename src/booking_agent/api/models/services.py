from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

from booking_agent.domain.services.models import Service


class ServiceCreate(BaseModel):
    name: str
    description: str | None = None
    duration_minutes: Annotated[int, Field(gt=0)]


class ServiceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    duration_minutes: Annotated[int, Field(gt=0)] | None = None


class ServiceOut(BaseModel):
    id: str
    name: str
    description: str | None
    duration_minutes: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, service: Service) -> ServiceOut:
        return cls(
            id=service.id,
            name=service.name,
            description=service.description,
            duration_minutes=service.duration_minutes,
            is_active=service.is_active,
            created_at=service.created_at,
            updated_at=service.updated_at,
        )


class ServiceImpactEmployee(BaseModel):
    id: str
    name: str


class ServiceImpactAppointment(BaseModel):
    id: str
    title: str
    start_time: datetime
    status: str


class ServiceImpactOut(BaseModel):
    employees: list[ServiceImpactEmployee]
    appointments: list[ServiceImpactAppointment]
