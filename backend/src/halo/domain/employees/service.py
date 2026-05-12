from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.employees.dao import EmployeeDAO
from halo.domain.employees.models import Employee
from halo.exceptions import DuplicateError, NotFoundError


@dataclass
class EmployeeService:
    """Manages employee creation, update, activation, and service assignment."""

    session: AsyncSession
    _dao: EmployeeDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = EmployeeDAO(self.session)

    async def create(self, name: str, email: str, phone: str | None = None) -> Employee:
        existing = await self._dao.get_by_email(email)
        if existing is not None:
            raise DuplicateError(f"Employee with email '{email}' already exists")
        employee = Employee.new(name=name, email=email, phone=phone)
        return await self._dao.create(employee)

    async def get(self, employee_id: str) -> Employee:
        employee = await self._dao.get_by_id(employee_id)
        if employee is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        return employee

    async def list(self, include_inactive: bool = False) -> list[Employee]:
        return await self._dao.list_all(include_inactive=include_inactive)

    async def update(
        self,
        employee_id: str,
        name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
    ) -> Employee:
        employee = await self._dao.get_by_id(employee_id)
        if employee is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        if name is not None:
            employee.name = name
        if email is not None:
            employee.email = email
        if phone is not None:
            employee.phone = phone
        return await self._dao.update(employee)

    async def deactivate(self, employee_id: str) -> bool:
        employee = await self._dao.get_by_id(employee_id)
        if employee is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        return await self._dao.deactivate(employee_id)

    async def reactivate(self, employee_id: str) -> bool:
        employee = await self._dao.get_by_id(employee_id)
        if employee is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        return await self._dao.reactivate(employee_id)

    async def assign_service(self, employee_id: str, service_id: str) -> None:
        await self._dao.assign_service(employee_id, service_id)

    async def unassign_service(self, employee_id: str, service_id: str) -> None:
        await self._dao.unassign_service(employee_id, service_id)

    async def list_services(self, employee_id: str) -> list[str]:
        return await self._dao.list_services(employee_id)

    async def list_capable_employees(self, service_id: str) -> list[Employee]:
        return await self._dao.list_capable_employees(service_id)
