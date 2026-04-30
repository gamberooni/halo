from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, model_validator

from booking_agent.domain.leaves.models import EmployeeLeave, LeaveType


class LeaveCreate(BaseModel):
    from_date: date
    to_date: date
    leave_type: str
    notes: str | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> LeaveCreate:
        if self.to_date < self.from_date:
            raise ValueError("to_date must be on or after from_date")
        if self.leave_type not in LeaveType.__members__.values():
            raise ValueError(f"leave_type must be one of: {', '.join(v.value for v in LeaveType)}")
        return self


class LeaveOut(BaseModel):
    id: str
    employee_id: str
    from_date: date
    to_date: date
    leave_type: str
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, leave: EmployeeLeave) -> LeaveOut:
        return cls(
            id=leave.id,
            employee_id=leave.employee_id,
            from_date=leave.from_date,
            to_date=leave.to_date,
            leave_type=leave.leave_type.value,
            notes=leave.notes,
            created_at=leave.created_at,
            updated_at=leave.updated_at,
        )
