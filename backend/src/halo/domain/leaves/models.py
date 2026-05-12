from __future__ import annotations

from datetime import date, datetime, UTC
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

from halo.exceptions import BadRequestError

if TYPE_CHECKING:
    from halo.infrastructure.orm import EmployeeLeave as EmployeeLeaveORM


class LeaveType(StrEnum):
    ANNUAL_LEAVE = "annual_leave"
    SICK_LEAVE = "sick_leave"
    MATERNITY_LEAVE = "maternity_leave"
    PATERNITY_LEAVE = "paternity_leave"
    EMERGENCY_LEAVE = "emergency_leave"
    OTHER = "other"


class EmployeeLeave(BaseModel):
    id: str
    employee_id: str
    from_date: date
    to_date: date
    leave_type: LeaveType
    notes: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        employee_id: str,
        from_date: date,
        to_date: date,
        leave_type: LeaveType,
        notes: str | None = None,
    ) -> EmployeeLeave:
        if to_date < from_date:
            raise BadRequestError("to_date must be on or after from_date")
        return cls(
            id=str(uuid4()),
            employee_id=employee_id,
            from_date=from_date,
            to_date=to_date,
            leave_type=leave_type,
            notes=notes,
        )

    def to_orm(self) -> EmployeeLeaveORM:
        from halo.infrastructure.orm import EmployeeLeave as EmployeeLeaveORM

        return EmployeeLeaveORM(
            id=self.id,
            employee_id=self.employee_id,
            from_date=self.from_date,
            to_date=self.to_date,
            leave_type=self.leave_type.value,
            notes=self.notes,
        )
