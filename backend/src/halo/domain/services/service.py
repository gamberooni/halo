from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.services.dao import ServiceDAO
from halo.domain.services.models import Service
from halo.exceptions import NotFoundError


@dataclass
class ServiceService:
    """Manages the service catalog: create, update, activate/deactivate, and search."""

    session: AsyncSession
    _dao: ServiceDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = ServiceDAO(self.session)

    async def create(
        self,
        name: str,
        description: str | None = None,
        duration_minutes: int = 60,
    ) -> Service:
        service = Service.new(name=name, description=description, duration_minutes=duration_minutes)
        return await self._dao.create(service)

    async def get(self, service_id: str) -> Service:
        service = await self._dao.get_by_id(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} not found")
        return service

    async def list(self, include_inactive: bool = False) -> list[Service]:
        return await self._dao.list_all(include_inactive=include_inactive)

    async def update(
        self,
        service_id: str,
        name: str | None = None,
        description: str | None = None,
        duration_minutes: int | None = None,
    ) -> Service:
        service = await self._dao.get_by_id(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} not found")
        if name is not None:
            service.name = name
        if description is not None:
            service.description = description
        if duration_minutes is not None:
            service.duration_minutes = duration_minutes
        return await self._dao.update(service)

    async def deactivate(self, service_id: str) -> None:
        service = await self._dao.get_by_id(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} not found")
        await self._dao.deactivate(service_id)

    async def reactivate(self, service_id: str) -> None:
        service = await self._dao.get_by_id(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} not found")
        await self._dao.reactivate(service_id)

    async def delete(self, service_id: str) -> bool:
        service = await self._dao.get_by_id(service_id)
        if service is None:
            raise NotFoundError(f"Service {service_id} not found")
        return await self._dao.delete(service_id)

    async def search_by_name(self, query: str) -> list[Service]:
        return await self._dao.search_by_name(query)
