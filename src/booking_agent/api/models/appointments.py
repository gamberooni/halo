from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, model_validator

from booking_agent.domain.appointments.models import Appointment


class AppointmentCreate(BaseModel):
    title: str
    start_time: datetime
    end_time: datetime
    description: str | None = None
    employee_id: str | None = None
    customer_id: str | None = None
    service_id: str | None = None
    customer_name: str | None = None
    customer_email: str | None = None
    customer_phone: str | None = None
    outlet_id: str | None = None

    @model_validator(mode="after")
    def end_after_start(self) -> AppointmentCreate:
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AppointmentOut(BaseModel):
    id: str
    title: str
    description: str | None
    start_time: datetime
    end_time: datetime
    status: str
    employee_id: str | None
    customer_id: str | None
    service_id: str | None
    outlet_id: str | None = None
    customer_name: str | None = None
    customer_email: str | None = None
    customer_phone: str | None = None
    employee_name: str | None = None
    service_name: str | None = None
    outlet_name: str | None = None
    created_at: datetime
    updated_at: datetime
    dry_run: bool = False

    @classmethod
    def from_domain(
        cls,
        appointment: Appointment,
        dry_run: bool = False,
        *,
        customer_name: str | None = None,
        customer_email: str | None = None,
        customer_phone: str | None = None,
        employee_name: str | None = None,
        service_name: str | None = None,
        outlet_name: str | None = None,
    ) -> AppointmentOut:
        return cls(
            id=appointment.id,
            title=appointment.title,
            description=appointment.description,
            start_time=appointment.start_time,
            end_time=appointment.end_time,
            status=appointment.status.value,
            employee_id=appointment.employee_id,
            customer_id=appointment.customer_id,
            service_id=appointment.service_id,
            outlet_id=appointment.outlet_id,
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            employee_name=employee_name,
            service_name=service_name,
            outlet_name=outlet_name,
            created_at=appointment.created_at,
            updated_at=appointment.updated_at,
            dry_run=dry_run,
        )


class AppointmentListOut(BaseModel):
    appointments: list[AppointmentOut]

    @classmethod
    def from_domain(cls, appointments: list[Appointment]) -> AppointmentListOut:
        return cls(appointments=[AppointmentOut.from_domain(a) for a in appointments])


class AppointmentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    start_time: datetime | None = None
    employee_id: str | None = None
    service_id: str | None = None
    clear_employee: bool = False

    @model_validator(mode="after")
    def at_least_one_field(self) -> AppointmentUpdate:
        data_fields = {
            self.title,
            self.description,
            self.start_time,
            self.employee_id,
            self.service_id,
        }
        if all(f is None for f in data_fields):
            raise ValueError(
                "At least one of title, description, start_time, "
                "employee_id, service_id must be provided"
            )
        return self
