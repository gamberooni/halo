from __future__ import annotations

from pydantic import BaseModel

from booking_agent.api.models.availability import SlotOut
from booking_agent.api.models.employees import EmployeeOut
from booking_agent.domain.smart_booking.models import EmployeeAvailability


class EmployeeAvailabilityOut(BaseModel):
    employee: EmployeeOut
    slots: list[SlotOut]

    @classmethod
    def from_domain(cls, ea: EmployeeAvailability) -> EmployeeAvailabilityOut:
        return cls(
            employee=EmployeeOut.from_domain(ea.employee),
            slots=[SlotOut.from_domain(s) for s in ea.slots],
        )
