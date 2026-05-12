from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.services.models import Service
from halo.exceptions import NotFoundError
from halo.infrastructure.orm import Service as ServiceORM


@dataclass
class ServiceDAO:
    """CRUD operations for bookable service catalog entries."""

    session: AsyncSession

    async def create(self, service: Service) -> Service:
        self.session.add(service.to_orm())
        await self.session.commit()
        return service

    async def get_by_id(self, service_id: str) -> Service | None:
        row = await self.session.get(ServiceORM, service_id)
        return _from_row(row) if row else None

    async def list_all(self, include_inactive: bool = False) -> list[Service]:
        stmt = select(ServiceORM).order_by(ServiceORM.name)
        if not include_inactive:
            stmt = stmt.where(ServiceORM.is_active.is_(True))
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]

    async def update(self, service: Service) -> Service:
        row = await self.session.get(ServiceORM, service.id)
        if row is None:
            raise NotFoundError(f"Service {service.id} not found")
        row.name = service.name
        row.description = service.description
        row.duration_minutes = service.duration_minutes
        await self.session.commit()
        return service

    async def deactivate(self, service_id: str) -> bool:
        row = await self.session.get(ServiceORM, service_id)
        if row is None:
            return False
        row.is_active = False
        await self.session.commit()
        return True

    async def reactivate(self, service_id: str) -> bool:
        row = await self.session.get(ServiceORM, service_id)
        if row is None:
            return False
        row.is_active = True
        await self.session.commit()
        return True

    async def delete(self, service_id: str) -> bool:
        row = await self.session.get(ServiceORM, service_id)
        if row is None:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    async def get_by_ids(self, ids: list[str]) -> list[Service]:
        if not ids:
            return []
        stmt = select(ServiceORM).where(ServiceORM.id.in_(ids))
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]

    async def search_by_name(self, query: str) -> list[Service]:
        stmt = (
            select(ServiceORM)
            .where(
                ServiceORM.name.ilike(f"%{query}%"),
                ServiceORM.is_active.is_(True),
            )
            .order_by(ServiceORM.name)
        )
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]


def _from_row(row: ServiceORM) -> Service:
    return Service(
        id=row.id,
        name=row.name,
        description=row.description,
        duration_minutes=row.duration_minutes,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
