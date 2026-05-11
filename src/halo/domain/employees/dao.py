from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.employees.models import Employee
from halo.exceptions import NotFoundError
from halo.infrastructure.orm import Employee as EmployeeORM
from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM
from halo.infrastructure.orm import EmployeeService as EmployeeServiceORM
from halo.infrastructure.orm import User as UserORM


@dataclass
class EmployeeDAO:
    """CRUD operations for employee records, service and outlet assignment."""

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
        emp.outlet_ids = await self.list_outlets(employee_id)
        return emp

    async def get_by_email(self, email: str) -> Employee | None:
        result = await self.session.execute(select(EmployeeORM).where(EmployeeORM.email == email))
        row = result.scalar_one_or_none()
        if row is None:
            return None
        emp = _from_row(row)
        emp.outlet_ids = await self.list_outlets(emp.id)
        return emp

    async def list_all(self, include_inactive: bool = False) -> list[Employee]:
        linked_subq = (
            select(UserORM.id)
            .where(
                UserORM.employee_id == EmployeeORM.id,
                UserORM.is_active.is_(True),
            )
            .correlate(EmployeeORM)
        )
        stmt = select(EmployeeORM, linked_subq.exists().label("linked")).order_by(EmployeeORM.name)
        if not include_inactive:
            stmt = stmt.where(EmployeeORM.is_active.is_(True))
        result = await self.session.execute(stmt)
        employees = []
        all_ids: list[str] = []
        for emp_row, linked in result.all():
            emp = _from_row(emp_row)
            emp.linked = bool(linked)
            employees.append(emp)
            all_ids.append(emp.id)

        if all_ids:
            outlets_result = await self.session.execute(
                select(EmployeeOutletORM.employee_id, EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id.in_(all_ids)
                )
            )
            outlet_map: dict[str, list[str]] = {}
            for eid, oid in outlets_result.all():
                outlet_map.setdefault(eid, []).append(oid)
            for emp in employees:
                emp.outlet_ids = outlet_map.get(emp.id, [])

        return employees

    async def update(self, employee: Employee) -> Employee:
        row = await self.session.get(EmployeeORM, employee.id)
        if row is None:
            raise NotFoundError(f"Employee {employee.id} not found")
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
            self.session.add(EmployeeServiceORM(employee_id=employee_id, service_id=service_id))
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
        employees = [_from_row(r) for r in result.scalars().all()]
        all_ids = [emp.id for emp in employees]
        if all_ids:
            outlets_result = await self.session.execute(
                select(EmployeeOutletORM.employee_id, EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id.in_(all_ids)
                )
            )
            outlet_map: dict[str, list[str]] = {}
            for eid, oid in outlets_result.all():
                outlet_map.setdefault(eid, []).append(oid)
            for emp in employees:
                emp.outlet_ids = outlet_map.get(emp.id, [])
        return employees

    async def get_by_ids(self, employee_ids: list[str]) -> list[Employee]:
        """Fetch multiple employees by ID in one query, including outlet_ids."""
        if not employee_ids:
            return []
        linked_subq = (
            select(UserORM.id)
            .where(
                UserORM.employee_id == EmployeeORM.id,
                UserORM.is_active.is_(True),
            )
            .correlate(EmployeeORM)
        )
        stmt = select(EmployeeORM, linked_subq.exists().label("linked")).where(
            EmployeeORM.id.in_(employee_ids)
        )
        result = await self.session.execute(stmt)
        employees = []
        for emp_row, linked in result.all():
            emp = _from_row(emp_row)
            emp.linked = bool(linked)
            employees.append(emp)
        if employees:
            outlets_result = await self.session.execute(
                select(EmployeeOutletORM.employee_id, EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id.in_(employee_ids)
                )
            )
            outlet_map: dict[str, list[str]] = {}
            for eid, oid in outlets_result.all():
                outlet_map.setdefault(eid, []).append(oid)
            for emp in employees:
                emp.outlet_ids = outlet_map.get(emp.id, [])
        return employees

    async def list_services_for_employees(self, employee_ids: list[str]) -> dict[str, list[str]]:
        """Return a mapping of employee_id → list[service_id] for all given employees."""
        if not employee_ids:
            return {}
        result = await self.session.execute(
            select(EmployeeServiceORM.employee_id, EmployeeServiceORM.service_id).where(
                EmployeeServiceORM.employee_id.in_(employee_ids)
            )
        )
        svc_map: dict[str, list[str]] = {}
        for eid, sid in result.all():
            svc_map.setdefault(eid, []).append(sid)
        return svc_map

    async def list_outlets_for_employees(self, employee_ids: list[str]) -> dict[str, list[str]]:
        """Return a mapping of employee_id → list[outlet_id] for all given employees."""
        if not employee_ids:
            return {}
        result = await self.session.execute(
            select(EmployeeOutletORM.employee_id, EmployeeOutletORM.outlet_id).where(
                EmployeeOutletORM.employee_id.in_(employee_ids)
            )
        )
        outlet_map: dict[str, list[str]] = {}
        for eid, oid in result.all():
            outlet_map.setdefault(eid, []).append(oid)
        return outlet_map

    async def list_outlets(self, employee_id: str) -> list[str]:
        result = await self.session.execute(
            select(EmployeeOutletORM.outlet_id).where(EmployeeOutletORM.employee_id == employee_id)
        )
        return list(result.scalars().all())

    async def assign_outlet(self, employee_id: str, outlet_id: str) -> None:
        existing = await self.session.get(EmployeeOutletORM, (employee_id, outlet_id))
        if existing is None:
            self.session.add(EmployeeOutletORM(employee_id=employee_id, outlet_id=outlet_id))
            await self.session.commit()

    async def unassign_outlet(self, employee_id: str, outlet_id: str) -> None:
        row = await self.session.get(EmployeeOutletORM, (employee_id, outlet_id))
        if row is not None:
            await self.session.delete(row)
            await self.session.commit()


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
