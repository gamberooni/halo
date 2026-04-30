from __future__ import annotations

import os

import pytest_asyncio
from sqlalchemy import text

from booking_agent.domain.services.service import ServiceService
from booking_agent.infrastructure.database import Database

TEST_DSN = os.getenv(
    "TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"
)


@pytest_asyncio.fixture
async def db_svc():
    db = Database(TEST_DSN)
    db.connect(use_null_pool=True)
    async with db.engine.begin() as conn:
        await conn.execute(text("TRUNCATE services RESTART IDENTITY CASCADE"))
    yield db
    await db.close()


class TestSearchService:
    async def test_search_service_fuzzy_match(self, db_svc: Database):
        async with db_svc.session() as session:
            svc = ServiceService(session=session)
            await svc.create(name="Classic Facial", duration_minutes=60)
            await svc.create(name="Deep Tissue Massage", duration_minutes=90)
            await svc.create(name="Express Manicure", duration_minutes=30)

            results = await svc.search_by_name("facial")
            assert len(results) == 1
            assert results[0].name == "Classic Facial"

            results = await svc.search_by_name("massage")
            assert len(results) == 1
            assert results[0].name == "Deep Tissue Massage"

    async def test_search_service_no_match(self, db_svc: Database):
        async with db_svc.session() as session:
            svc = ServiceService(session=session)
            await svc.create(name="Haircut", duration_minutes=30)

            results = await svc.search_by_name("pedicure")
            assert len(results) == 0
