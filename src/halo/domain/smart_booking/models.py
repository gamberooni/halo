from __future__ import annotations

from pydantic import BaseModel

from halo.domain.employees.models import Employee
from halo.domain.availability.models import TimeSlot


class EmployeeAvailability(BaseModel):
    employee: Employee
    slots: list[TimeSlot]
