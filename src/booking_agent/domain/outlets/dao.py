from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.outlets.models import Outlet
from booking_agent.infrastructure.orm import Outlet as OutletORM
from booking_agent.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM


def _outlet_from_row(row: OutletORM) -> Outlet:
    return Outlet(
        id=row.id,
        name=row.name,
        address=row.address,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class OutletDAO:
    session: AsyncSession

    async def create(self, outlet: Outlet) -> Outlet:
        self.session.add(outlet.to_orm())
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise ValueError(f"Outlet with name '{outlet.name}' already exists") from e
        return outlet

    async def list_all(self, include_inactive: bool = False) -> list[Outlet]:
        stmt = select(OutletORM).order_by(OutletORM.name)
        if not include_inactive:
            stmt = stmt.where(OutletORM.is_active == True)  # noqa: E712
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_outlet_from_row(r) for r in rows]

    async def get(self, outlet_id: str) -> Outlet | None:
        row = await self.session.get(OutletORM, outlet_id)
        if row is None:
            return None
        return _outlet_from_row(row)

    async def update(
        self,
        outlet_id: str,
        name: str | None = None,
        address: str | None = None,
        is_active: bool | None = None,
    ) -> Outlet:
        row = await self.session.get(OutletORM, outlet_id)
        if row is None:
            raise ValueError(f"Outlet {outlet_id} not found")
        if name is not None:
            row.name = name
        if address is not None:
            row.address = address
        if is_active is not None:
            row.is_active = is_active
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise ValueError(f"Outlet with name '{name}' already exists") from e
        await self.session.refresh(row)
        return _outlet_from_row(row)

    async def assign_employee(self, outlet_id: str, employee_id: str) -> None:
        stmt = (
            pg_insert(EmployeeOutletORM)
            .values(outlet_id=outlet_id, employee_id=employee_id)
            .on_conflict_do_nothing(index_elements=["outlet_id", "employee_id"])
        )
        await self.session.execute(stmt)
        await self.session.commit()

    async def unassign_employee(self, outlet_id: str, employee_id: str) -> bool:
        result = await self.session.execute(
            delete(EmployeeOutletORM)
            .where(EmployeeOutletORM.outlet_id == outlet_id)
            .where(EmployeeOutletORM.employee_id == employee_id)
        )
        if result.rowcount == 0:
            await self.session.rollback()
            return False
        await self.session.commit()
        return True

    async def list_employee_ids(self, outlet_id: str) -> list[str]:
        result = await self.session.execute(
            select(EmployeeOutletORM.employee_id).where(EmployeeOutletORM.outlet_id == outlet_id)
        )
        return [row[0] for row in result.all()]
