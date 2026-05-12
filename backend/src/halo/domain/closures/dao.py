from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, UTC

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.closures.models import BusinessClosure, ClosureType
from halo.infrastructure.orm import BusinessClosure as BusinessClosureORM


def _closure_from_row(row: BusinessClosureORM) -> BusinessClosure:
    return BusinessClosure(
        id=row.id,
        outlet_id=row.outlet_id,
        from_datetime=row.from_datetime,
        to_datetime=row.to_datetime,
        name=row.name,
        closure_type=ClosureType(row.closure_type),
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class BusinessClosureDAO:
    """CRUD operations for business closure records."""

    session: AsyncSession

    async def create(self, closure: BusinessClosure) -> BusinessClosure:
        self.session.add(closure.to_orm())
        await self.session.commit()
        return closure

    async def list_by_range(
        self, outlet_id: str, from_date: date, to_date: date
    ) -> list[BusinessClosure]:
        # Convert date boundaries to datetime boundaries (full days in UTC)
        range_start = datetime.combine(from_date, time.min).replace(tzinfo=UTC)
        range_end = datetime.combine(to_date, time.max).replace(tzinfo=UTC)
        result = await self.session.execute(
            select(BusinessClosureORM)
            .where(BusinessClosureORM.outlet_id == outlet_id)
            .where(BusinessClosureORM.from_datetime <= range_end)
            .where(BusinessClosureORM.to_datetime >= range_start)
            .order_by(BusinessClosureORM.from_datetime)
        )
        rows = result.scalars().all()
        return [_closure_from_row(r) for r in rows]

    async def get_for_date(self, outlet_id: str, date: date) -> BusinessClosure | None:
        # Return any closure whose window overlaps the given date at all
        day_start = datetime.combine(date, time.min).replace(tzinfo=UTC)
        day_end = datetime.combine(date, time.max).replace(tzinfo=UTC)
        result = await self.session.execute(
            select(BusinessClosureORM)
            .where(BusinessClosureORM.outlet_id == outlet_id)
            .where(BusinessClosureORM.from_datetime <= day_end)
            .where(BusinessClosureORM.to_datetime >= day_start)
            .order_by(BusinessClosureORM.from_datetime)
        )
        row = result.scalars().first()
        if row is None:
            return None
        return _closure_from_row(row)

    async def get_for_datetime_range(
        self, outlet_id: str, start: datetime, end: datetime
    ) -> list[BusinessClosure]:
        """Return all closures whose window overlaps the given datetime range."""
        result = await self.session.execute(
            select(BusinessClosureORM)
            .where(BusinessClosureORM.outlet_id == outlet_id)
            .where(BusinessClosureORM.from_datetime < end)
            .where(BusinessClosureORM.to_datetime > start)
            .order_by(BusinessClosureORM.from_datetime)
        )
        rows = result.scalars().all()
        return [_closure_from_row(r) for r in rows]

    async def delete(self, closure_id: str) -> bool:
        result = await self.session.execute(
            delete(BusinessClosureORM).where(BusinessClosureORM.id == closure_id)
        )
        if result.rowcount == 0:
            await self.session.rollback()
            return False
        await self.session.commit()
        return True
