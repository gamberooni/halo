from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.outlets.outlet_service_models import OutletService
from halo.infrastructure.orm import OutletService as OutletServiceORM


def _from_row(row: OutletServiceORM) -> OutletService:
    return OutletService(
        outlet_id=row.outlet_id,
        service_id=row.service_id,
        is_active=row.is_active,
    )


@dataclass
class OutletServiceDAO:
    """CRUD operations for outlet-level service availability toggles."""

    session: AsyncSession

    async def list_for_outlet(self, outlet_id: str) -> list[OutletService]:
        result = await self.session.execute(
            select(OutletServiceORM).where(OutletServiceORM.outlet_id == outlet_id)
        )
        return [_from_row(r) for r in result.scalars().all()]

    async def upsert(self, outlet_id: str, service_id: str, is_active: bool) -> OutletService:
        stmt = (
            pg_insert(OutletServiceORM)
            .values(outlet_id=outlet_id, service_id=service_id, is_active=is_active)
            .on_conflict_do_update(
                index_elements=["outlet_id", "service_id"],
                set_={"is_active": is_active},
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
        return OutletService(outlet_id=outlet_id, service_id=service_id, is_active=is_active)
