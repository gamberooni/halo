from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.leaves.dao import EmployeeLeaveDAO
from halo.domain.leaves.models import EmployeeLeave, LeaveType
from halo.exceptions import NotFoundError


@dataclass
class EmployeeLeaveService:
    """Manages employee leave records with employee validation."""

    session: AsyncSession
    _dao: EmployeeLeaveDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = EmployeeLeaveDAO(self.session)

    async def add_leave(
        self,
        employee_id: str,
        from_date: date,
        to_date: date,
        leave_type: LeaveType,
        notes: str | None = None,
    ) -> EmployeeLeave:
        from halo.domain.employees.dao import EmployeeDAO

        emp_dao = EmployeeDAO(self.session)
        emp = await emp_dao.get_by_id(employee_id)
        if emp is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        leave = EmployeeLeave.new(
            employee_id=employee_id,
            from_date=from_date,
            to_date=to_date,
            leave_type=leave_type,
            notes=notes,
        )
        return await self._dao.create(leave)

    async def list_by_employee(
        self,
        employee_id: str,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> list[EmployeeLeave]:
        return await self._dao.list_by_employee(employee_id, from_date=from_date, to_date=to_date)

    async def list_by_range(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
    ) -> list[EmployeeLeave]:
        return await self._dao.list_by_range(from_date, to_date, employee_id=employee_id)

    async def delete(self, leave_id: str) -> bool:
        return await self._dao.delete(leave_id)
