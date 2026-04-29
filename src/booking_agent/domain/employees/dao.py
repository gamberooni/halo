from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.employees.models import Employee
from booking_agent.infrastructure.orm import Employee as EmployeeORM
from booking_agent.infrastructure.orm import EmployeeService as EmployeeServiceORM
from booking_agent.infrastructure.orm import User as UserORM


@dataclass
class EmployeeDAO:
    session: AsyncSession

    async def create(self, employee: Employee) -> Employee:
        self.session.add(employee.to_orm())
        await self.session.commit()
        return employee

    async def get_by_id(self, employee_id: str) -> Employee | None:
        linked_subq = (
            select(UserORM.id)
            .where(
                UserORM.employee_id == EmployeeORM.id,
                UserORM.is_active.is_(True),
            )
            .correlate(EmployeeORM)
        )
        result = await self.session.execute(
            select(EmployeeORM, linked_subq.exists().label("linked")).where(
                EmployeeORM.id == employee_id
            )
        )
        row = result.one_or_none()
        if row is None:
            return None
        emp_row, linked = row
        emp = _from_row(emp_row)
        emp.linked = bool(linked)
        return emp

    async def get_by_email(self, email: str) -> Employee | None:
        result = await self.session.execute(
            select(EmployeeORM).where(EmployeeORM.email == email)
        )
        row = result.scalar_one_or_none()
        return _from_row(row) if row else None

    async def list_all(self, include_inactive: bool = False) -> list[Employee]:
        linked_subq = (
            select(UserORM.id)
            .where(
                UserORM.employee_id == EmployeeORM.id,
                UserORM.is_active.is_(True),
            )
            .correlate(EmployeeORM)
        )
        stmt = select(EmployeeORM, linked_subq.exists().label("linked")).order_by(
            EmployeeORM.name
        )
        if not include_inactive:
            stmt = stmt.where(EmployeeORM.is_active.is_(True))
        result = await self.session.execute(stmt)
        employees = []
        for emp_row, linked in result.all():
            emp = _from_row(emp_row)
            emp.linked = bool(linked)
            employees.append(emp)
        return employees

    async def update(self, employee: Employee) -> Employee:
        row = await self.session.get(EmployeeORM, employee.id)
        if row is None:
            raise ValueError(f"Employee {employee.id} not found")
        row.name = employee.name
        row.email = employee.email
        row.phone = employee.phone
        await self.session.commit()
        return employee

    async def deactivate(self, employee_id: str) -> bool:
        row = await self.session.get(EmployeeORM, employee_id)
        if row is None:
            return False
        row.is_active = False
        await self.session.commit()
        return True

    async def reactivate(self, employee_id: str) -> bool:
        row = await self.session.get(EmployeeORM, employee_id)
        if row is None:
            return False
        row.is_active = True
        await self.session.commit()
        return True

    async def assign_service(self, employee_id: str, service_id: str) -> None:
        existing = await self.session.get(EmployeeServiceORM, (employee_id, service_id))
        if existing is None:
            self.session.add(
                EmployeeServiceORM(employee_id=employee_id, service_id=service_id)
            )
            await self.session.commit()

    async def unassign_service(self, employee_id: str, service_id: str) -> None:
        row = await self.session.get(EmployeeServiceORM, (employee_id, service_id))
        if row is not None:
            await self.session.delete(row)
            await self.session.commit()

    async def list_services(self, employee_id: str) -> list[str]:
        result = await self.session.execute(
            select(EmployeeServiceORM.service_id).where(
                EmployeeServiceORM.employee_id == employee_id
            )
        )
        return list(result.scalars().all())

    async def list_capable_employees(self, service_id: str) -> list[Employee]:
        result = await self.session.execute(
            select(EmployeeORM)
            .join(EmployeeServiceORM, EmployeeORM.id == EmployeeServiceORM.employee_id)
            .where(EmployeeServiceORM.service_id == service_id)
            .where(EmployeeORM.is_active.is_(True))
            .order_by(EmployeeORM.name)
        )
        return [_from_row(r) for r in result.scalars().all()]


def _from_row(row: EmployeeORM) -> Employee:
    return Employee(
        id=row.id,
        name=row.name,
        email=row.email,
        phone=row.phone,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
