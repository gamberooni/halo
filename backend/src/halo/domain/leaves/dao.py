from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.leaves.models import EmployeeLeave, LeaveType
from halo.exceptions import ConflictError
from halo.infrastructure.orm import EmployeeLeave as EmployeeLeaveORM


def _leave_from_row(row: EmployeeLeaveORM) -> EmployeeLeave:
    return EmployeeLeave(
        id=row.id,
        employee_id=row.employee_id,
        from_date=row.from_date,
        to_date=row.to_date,
        leave_type=LeaveType(row.leave_type),
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class EmployeeLeaveDAO:
    """CRUD operations for employee leave records with overlap detection."""

    session: AsyncSession

    async def create(self, leave: EmployeeLeave) -> EmployeeLeave:
        existing = await self.session.execute(
            select(EmployeeLeaveORM)
            .where(EmployeeLeaveORM.employee_id == leave.employee_id)
            .where(EmployeeLeaveORM.from_date <= leave.to_date)
            .where(EmployeeLeaveORM.to_date >= leave.from_date)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError(
                f"Employee {leave.employee_id} already has leave overlapping "
                f"{leave.from_date} to {leave.to_date}"
            )
        self.session.add(leave.to_orm())
        await self.session.commit()
        return leave

    async def list_by_employee(
        self,
        employee_id: str,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> list[EmployeeLeave]:
        stmt = (
            select(EmployeeLeaveORM)
            .where(EmployeeLeaveORM.employee_id == employee_id)
            .order_by(EmployeeLeaveORM.from_date)
        )
        if from_date is not None:
            stmt = stmt.where(EmployeeLeaveORM.to_date >= from_date)
        if to_date is not None:
            stmt = stmt.where(EmployeeLeaveORM.from_date <= to_date)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_leave_from_row(r) for r in rows]

    async def list_by_range(
        self,
        from_date: date,
        to_date: date,
        employee_id: str | None = None,
    ) -> list[EmployeeLeave]:
        stmt = (
            select(EmployeeLeaveORM)
            .where(EmployeeLeaveORM.from_date <= to_date)
            .where(EmployeeLeaveORM.to_date >= from_date)
            .order_by(EmployeeLeaveORM.from_date, EmployeeLeaveORM.employee_id)
        )
        if employee_id is not None:
            stmt = stmt.where(EmployeeLeaveORM.employee_id == employee_id)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_leave_from_row(r) for r in rows]

    async def is_on_leave(self, employee_id: str, date: date) -> bool:
        result = await self.session.execute(
            select(EmployeeLeaveORM)
            .where(EmployeeLeaveORM.employee_id == employee_id)
            .where(EmployeeLeaveORM.from_date <= date)
            .where(EmployeeLeaveORM.to_date >= date)
        )
        return result.scalar_one_or_none() is not None

    async def delete(self, leave_id: str) -> bool:
        result = await self.session.execute(
            delete(EmployeeLeaveORM).where(EmployeeLeaveORM.id == leave_id)
        )
        if result.rowcount == 0:
            await self.session.rollback()
            return False
        await self.session.commit()
        return True
