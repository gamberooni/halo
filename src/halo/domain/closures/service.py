from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.closures.dao import BusinessClosureDAO
from halo.domain.closures.models import BusinessClosure, ClosureType
from halo.exceptions import NotFoundError


@dataclass
class BusinessClosureService:
    """Manages business closures with outlet validation."""

    session: AsyncSession
    _dao: BusinessClosureDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = BusinessClosureDAO(self.session)

    async def add_closure(
        self,
        outlet_id: str,
        from_datetime: datetime,
        to_datetime: datetime,
        name: str,
        closure_type: ClosureType,
        notes: str | None = None,
    ) -> BusinessClosure:
        from halo.domain.outlets.dao import OutletDAO

        outlet_dao = OutletDAO(self.session)
        outlet = await outlet_dao.get(outlet_id)
        if outlet is None:
            raise NotFoundError(f"Outlet {outlet_id} not found")
        closure = BusinessClosure.new(
            outlet_id=outlet_id,
            from_datetime=from_datetime,
            to_datetime=to_datetime,
            name=name,
            closure_type=closure_type,
            notes=notes,
        )
        return await self._dao.create(closure)

    async def list_by_range(self, outlet_id: str, from_date, to_date) -> list[BusinessClosure]:
        return await self._dao.list_by_range(outlet_id, from_date, to_date)

    async def delete(self, closure_id: str) -> bool:
        return await self._dao.delete(closure_id)
