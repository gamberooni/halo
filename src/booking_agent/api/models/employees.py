from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from booking_agent.domain.employees.models import Employee


class EmployeeCreate(BaseModel):
    name: str
    email: str
    phone: str | None = None


class EmployeeUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None


class EmployeeOut(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None
    is_active: bool
    service_ids: list[str] = []
    outlet_ids: list[str] = []
    linked: bool = False
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(
        cls,
        employee: Employee,
        service_ids: list[str] | None = None,
        outlet_ids: list[str] | None = None,
        linked: bool = False,
    ) -> EmployeeOut:
        return cls(
            id=employee.id,
            name=employee.name,
            email=employee.email,
            phone=employee.phone,
            is_active=employee.is_active,
            service_ids=service_ids or [],
            outlet_ids=outlet_ids or employee.outlet_ids,
            linked=linked,
            created_at=employee.created_at,
            updated_at=employee.updated_at,
        )
