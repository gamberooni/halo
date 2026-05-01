from __future__ import annotations

import os

import httpx
import pytest_asyncio
from sqlalchemy import text
from httpx import ASGITransport

from booking_agent.api.app import create_app
from booking_agent.domain.auth.models import User, UserRole
from booking_agent.domain.auth.service import hash_password
from booking_agent.infrastructure.database import Database

TEST_DSN = os.getenv(
    "TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"
)

ALL_TABLES = (
    "appointments, availability_rule_services, availability_rules, "
    "availability_overrides, employee_schedules, employee_schedule_services, "
    "customer_ai_insights, customer_notes, employee_services, "
    "employees, customers, services, conversations, messages, "
    "token_blacklist, users, "
    "meta_template_configs, reply_snippets, "
    "blasts, blast_recipients, blast_opt_outs, "
    "outlets, employee_outlets, outlet_services, business_closures, employee_leaves"
)


async def _setup_db(tables: str = ALL_TABLES) -> Database:
    db = Database(TEST_DSN)
    db.connect(use_null_pool=True)
    async with db.engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    return db


async def _create_admin_user(db: Database) -> tuple[User, str]:
    from booking_agent.domain.auth.dao import UserDAO
    from booking_agent.domain.auth.service import AuthService

    async with db.session() as session:
        dao = UserDAO(session)
        hashed = hash_password("secret123")
        user = User.new(email="admin@example.com", password_hash=hashed, role=UserRole.ADMIN)
        user = await dao.create(user)
        auth_svc = AuthService(session)
        token = auth_svc.create_access_token(user)
    return user, token


@pytest_asyncio.fixture
async def client():
    db = await _setup_db()
    import booking_agent.api.deps as deps

    deps._db = db

    from booking_agent.api.limiter import limiter

    limiter._storage.reset()

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    deps._db = None
    await db.close()


@pytest_asyncio.fixture
async def auth_client():
    db = await _setup_db()
    import booking_agent.api.deps as deps

    deps._db = db

    from booking_agent.api.limiter import limiter

    limiter._storage.reset()

    _, token = await _create_admin_user(db)

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as c:
        yield c

    deps._db = None
    await db.close()
