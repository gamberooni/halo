from __future__ import annotations

from pydantic import BaseModel

from halo.domain.employees.models import Employee
from halo.domain.availability.models import TimeSlot


class EmployeeAvailability(BaseModel):
    """Pairs an employee with their available time slots on a given date."""

    employee: Employee
    slots: list[TimeSlot]
