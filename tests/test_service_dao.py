from __future__ import annotations

import pytest
from pydantic import ValidationError

from booking_agent.domain.services.dao import ServiceDAO
from booking_agent.domain.services.models import Service


class TestServiceDAO:
    async def test_create_and_get_by_id(self, service_dao: ServiceDAO):
        svc = Service.new("Haircut", "Standard haircut", 30)
        await service_dao.create(svc)
        result = await service_dao.get_by_id(svc.id)
        assert result is not None
        assert result.name == "Haircut"
        assert result.duration_minutes == 30

    async def test_list_all_ordered_by_name(self, service_dao: ServiceDAO):
        await service_dao.create(Service.new("Massage", duration_minutes=60))
        await service_dao.create(Service.new("Facial", duration_minutes=45))
        results = await service_dao.list_all()
        assert len(results) == 2
        assert results[0].name == "Facial"
        assert results[1].name == "Massage"

    async def test_update(self, service_dao: ServiceDAO):
        svc = Service.new("Old", duration_minutes=30)
        await service_dao.create(svc)
        svc.name = "Updated"
        svc.duration_minutes = 45
        await service_dao.update(svc)
        result = await service_dao.get_by_id(svc.id)
        assert result is not None
        assert result.name == "Updated"
        assert result.duration_minutes == 45

    async def test_delete(self, service_dao: ServiceDAO):
        svc = Service.new("Temp", duration_minutes=30)
        await service_dao.create(svc)
        assert await service_dao.delete(svc.id) is True
        assert await service_dao.get_by_id(svc.id) is None

    async def test_delete_unknown_returns_false(self, service_dao: ServiceDAO):
        assert await service_dao.delete("nonexistent") is False

    def test_zero_duration_raises_validation_error(self):
        with pytest.raises(ValidationError):
            Service.new("Invalid", duration_minutes=0)

    def test_negative_duration_raises_validation_error(self):
        with pytest.raises(ValidationError):
            Service.new("Invalid", duration_minutes=-10)

    async def test_search_by_name_case_insensitive(self, service_dao: ServiceDAO):
        await service_dao.create(Service.new("Classic Facial", duration_minutes=60))
        await service_dao.create(
            Service.new("Deep Tissue Massage", duration_minutes=90)
        )
        await service_dao.create(Service.new("Express Manicure", duration_minutes=30))
        results = await service_dao.search_by_name("facial")
        assert len(results) == 1
        assert results[0].name == "Classic Facial"

    async def test_search_by_name_excludes_inactive(self, service_dao: ServiceDAO):
        svc = Service.new("Luxury Facial", duration_minutes=60)
        await service_dao.create(svc)
        await service_dao.deactivate(svc.id)
        results = await service_dao.search_by_name("facial")
        assert len(results) == 0

    async def test_search_by_name_partial_match(self, service_dao: ServiceDAO):
        await service_dao.create(Service.new("Swedish Massage", duration_minutes=60))
        await service_dao.create(Service.new("Hot Stone Massage", duration_minutes=90))
        results = await service_dao.search_by_name("massage")
        assert len(results) == 2
