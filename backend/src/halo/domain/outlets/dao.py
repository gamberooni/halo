from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.outlets.models import Outlet
from halo.exceptions import DuplicateError, NotFoundError
from halo.infrastructure.orm import Employee as EmployeeORM
from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM
from halo.infrastructure.orm import Outlet as OutletORM
from halo.infrastructure.orm import OutletService as OutletServiceORM
from halo.infrastructure.orm import Service as ServiceORM
from halo.infrastructure.orm import User as UserORM


def _outlet_from_row(row: OutletORM) -> Outlet:
    return Outlet(
        id=row.id,
        name=row.name,
        address=row.address,
        phone=row.phone,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class OutletDAO:
    """CRUD operations for outlet records and employee-outlet assignments."""

    session: AsyncSession

    async def create(self, outlet: Outlet) -> Outlet:
        self.session.add(outlet.to_orm())
        try:
            await self.session.flush()
        except IntegrityError as e:
            await self.session.rollback()
            raise DuplicateError(f"Outlet with name '{outlet.name}' already exists") from e

        # Seed outlet_services: copy all active global services into this outlet's set
        active_services = await self.session.execute(
            select(ServiceORM.id).where(ServiceORM.is_active.is_(True))
        )
        for (service_id,) in active_services.all():
            self.session.add(
                OutletServiceORM(
                    outlet_id=outlet.id,
                    service_id=service_id,
                    is_active=True,
                )
            )
        await self.session.commit()
        return outlet

    async def seed_services_for_outlet(self, outlet_id: str) -> int:
        """Populate outlet_services for an outlet that has no rows yet.
        Only inserts rows for services not already present. Returns count inserted."""
        active_services = await self.session.execute(
            select(ServiceORM.id).where(ServiceORM.is_active.is_(True))
        )
        existing = await self.session.execute(
            select(OutletServiceORM.service_id).where(OutletServiceORM.outlet_id == outlet_id)
        )
        existing_ids = {row[0] for row in existing.all()}
        inserted = 0
        for (service_id,) in active_services.all():
            if service_id not in existing_ids:
                self.session.add(
                    OutletServiceORM(
                        outlet_id=outlet_id,
                        service_id=service_id,
                        is_active=True,
                    )
                )
                inserted += 1
        if inserted:
            await self.session.commit()
        return inserted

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
        phone: str | None = None,
        is_active: bool | None = None,
    ) -> Outlet:
        row = await self.session.get(OutletORM, outlet_id)
        if row is None:
            raise NotFoundError(f"Outlet {outlet_id} not found")
        if name is not None:
            row.name = name
        if address is not None:
            row.address = address
        if phone is not None:
            row.phone = phone
        if is_active is not None:
            row.is_active = is_active
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise DuplicateError(f"Outlet with name '{name}' already exists") from e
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

    async def get_outlet_admin_email(self, outlet_id: str) -> str | None:
        """Return the email of the outlet_admin user linked to this outlet, if any."""
        stmt = (
            select(UserORM.email)
            .join(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
            .join(EmployeeOutletORM, EmployeeORM.id == EmployeeOutletORM.employee_id)
            .where(EmployeeOutletORM.outlet_id == outlet_id)
            .where(UserORM.role == "outlet_admin")
            .where(UserORM.is_active.is_(True))
            .limit(1)
        )
        result = await self.session.execute(stmt)
        row = result.first()
        return row[0] if row else None

    async def get_outlet_admin_emails(self, outlet_ids: list[str]) -> dict[str, str | None]:
        """Return a mapping of outlet_id to outlet_admin email for all given outlets."""
        if not outlet_ids:
            return {}
        stmt = (
            select(EmployeeOutletORM.outlet_id, UserORM.email)
            .join(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
            .join(EmployeeOutletORM, EmployeeORM.id == EmployeeOutletORM.employee_id)
            .where(EmployeeOutletORM.outlet_id.in_(outlet_ids))
            .where(UserORM.role == "outlet_admin")
            .where(UserORM.is_active.is_(True))
        )
        result = await self.session.execute(stmt)
        email_map: dict[str, str | None] = dict.fromkeys(outlet_ids)
        for row in result.all():
            if email_map[row[0]] is None:
                email_map[row[0]] = row[1]
        return email_map

    async def list_outlet_ids_for_employee(self, employee_id: str) -> list[str]:
        """Return the outlet IDs the given employee is assigned to."""
        result = await self.session.execute(
            select(EmployeeOutletORM.outlet_id).where(EmployeeOutletORM.employee_id == employee_id)
        )
        return [row[0] for row in result.all()]

    async def add_service_to_all_outlets(self, service_id: str) -> None:
        """Add a new service to every existing outlet's service list (active by default)."""
        outlets = await self.list_all(include_inactive=True)
        for outlet in outlets:
            self.session.add(
                OutletServiceORM(
                    outlet_id=outlet.id,
                    service_id=service_id,
                    is_active=True,
                )
            )
        await self.session.commit()
