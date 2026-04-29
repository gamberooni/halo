from __future__ import annotations

from pydantic import BaseModel

from booking_agent.domain.employees.models import Employee
from booking_agent.domain.availability.models import TimeSlot


class EmployeeAvailability(BaseModel):
    employee: Employee
    slots: list[TimeSlot]
