from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.outlets.dao import OutletDAO
from halo.domain.outlets.models import Outlet
from halo.exceptions import NotFoundError


@dataclass
class OutletService:
    """Manages outlet lifecycle and employee-to-outlet assignment."""

    session: AsyncSession
    _dao: OutletDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = OutletDAO(self.session)

    async def create(
        self, name: str, address: str | None = None, phone: str | None = None
    ) -> Outlet:
        outlet = Outlet.new(name=name, address=address, phone=phone)
        return await self._dao.create(outlet)

    async def get(self, outlet_id: str) -> Outlet:
        outlet = await self._dao.get(outlet_id)
        if outlet is None:
            raise NotFoundError(f"Outlet {outlet_id} not found")
        return outlet

    async def list_all(self, include_inactive: bool = False) -> list[Outlet]:
        return await self._dao.list_all(include_inactive=include_inactive)

    async def update(
        self,
        outlet_id: str,
        name: str | None = None,
        address: str | None = None,
        phone: str | None = None,
        is_active: bool | None = None,
    ) -> Outlet:
        return await self._dao.update(
            outlet_id=outlet_id, name=name, address=address, phone=phone, is_active=is_active
        )

    async def assign_employee(self, outlet_id: str, employee_id: str) -> None:
        from halo.domain.employees.dao import EmployeeDAO

        outlet = await self._dao.get(outlet_id)
        if outlet is None:
            raise NotFoundError(f"Outlet {outlet_id} not found")
        emp_dao = EmployeeDAO(self.session)
        emp = await emp_dao.get_by_id(employee_id)
        if emp is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        await self._dao.assign_employee(outlet_id, employee_id)

    async def unassign_employee(self, outlet_id: str, employee_id: str) -> bool:
        from halo.domain.employees.dao import EmployeeDAO

        outlet = await self._dao.get(outlet_id)
        if outlet is None:
            raise NotFoundError(f"Outlet {outlet_id} not found")
        emp_dao = EmployeeDAO(self.session)
        emp = await emp_dao.get_by_id(employee_id)
        if emp is None:
            raise NotFoundError(f"Employee {employee_id} not found")
        return await self._dao.unassign_employee(outlet_id, employee_id)

    async def list_employee_ids(self, outlet_id: str) -> list[str]:
        return await self._dao.list_employee_ids(outlet_id)
