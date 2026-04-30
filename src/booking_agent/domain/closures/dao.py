from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.closures.models import BusinessClosure, ClosureType
from booking_agent.infrastructure.orm import BusinessClosure as BusinessClosureORM


def _closure_from_row(row: BusinessClosureORM) -> BusinessClosure:
    return BusinessClosure(
        id=row.id,
        outlet_id=row.outlet_id,
        date=row.date,
        name=row.name,
        closure_type=ClosureType(row.closure_type),
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class BusinessClosureDAO:
    session: AsyncSession

    async def create(self, closure: BusinessClosure) -> BusinessClosure:
        self.session.add(closure.to_orm())
        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise ValueError(
                f"A closure already exists for outlet {closure.outlet_id} on {closure.date}"
            ) from e
        return closure

    async def list_by_range(
        self, outlet_id: str, from_date: date, to_date: date
    ) -> list[BusinessClosure]:
        result = await self.session.execute(
            select(BusinessClosureORM)
            .where(BusinessClosureORM.outlet_id == outlet_id)
            .where(BusinessClosureORM.date >= from_date)
            .where(BusinessClosureORM.date <= to_date)
            .order_by(BusinessClosureORM.date)
        )
        rows = result.scalars().all()
        return [_closure_from_row(r) for r in rows]

    async def get_for_date(self, outlet_id: str, date: date) -> BusinessClosure | None:
        result = await self.session.execute(
            select(BusinessClosureORM)
            .where(BusinessClosureORM.outlet_id == outlet_id)
            .where(BusinessClosureORM.date == date)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return _closure_from_row(row)

    async def delete(self, closure_id: str) -> bool:
        result = await self.session.execute(
            delete(BusinessClosureORM).where(BusinessClosureORM.id == closure_id)
        )
        if result.rowcount == 0:
            await self.session.rollback()
            return False
        await self.session.commit()
        return True
