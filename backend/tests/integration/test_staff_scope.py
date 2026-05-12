from __future__ import annotations

import os

import httpx
import pytest_asyncio
from httpx import ASGITransport
from sqlalchemy import text

from halo.api.app import create_app
from halo.domain.auth.models import User, UserRole
from halo.domain.auth.service import hash_password
from halo.infrastructure.database import Database
from tests._tables import ALL_TABLES

TEST_DSN = os.getenv(
    "TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"
)


async def _setup_db():
    db = Database(TEST_DSN)
    db.connect(use_null_pool=True)
    async with db.engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {ALL_TABLES} RESTART IDENTITY CASCADE"))
    return db


async def _create_user(
    db: Database, email: str, role: UserRole, employee_id: str | None
) -> tuple[User, str]:
    from halo.domain.auth.dao import UserDAO
    from halo.domain.auth.service import AuthService

    async with db.session() as session:
        dao = UserDAO(session)
        hashed = hash_password("secret123")
        user = User.new(email=email, password_hash=hashed, role=role, employee_id=employee_id)
        user = await dao.create(user)
        token = AuthService(session).create_access_token(user)
    return user, token


@pytest_asyncio.fixture
async def scoped_env():
    import halo.api.deps as deps

    db = await _setup_db()
    deps._db = db
    from halo.api.limiter import limiter

    limiter._storage.reset()

    app = create_app()
    transport = ASGITransport(app=app)

    _, admin_token = await _create_user(db, "admin@test.com", UserRole.ADMIN, None)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
        e = await c.post(
            "/employees", json={"name": "StaffEmp", "email": "se@t.com"}, headers=admin_headers
        )
        eid = e.json()["id"]

    yield db, transport, eid, admin_token

    deps._db = None
    await db.close()


class TestRequireStaffScope:
    async def test_staff_with_employee_id_can_access(self, scoped_env):
        db, transport, eid, _ = scoped_env
        _, token = await _create_user(db, "staff@test.com", UserRole.STAFF, eid)

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            resp = await c.get(
                "/appointments",
                params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-02T00:00:00Z"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert resp.status_code == 200

    async def test_staff_without_employee_id_gets_403(self, scoped_env):
        db, transport, _, _ = scoped_env
        _, token = await _create_user(db, "staff2@test.com", UserRole.STAFF, None)

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            resp = await c.get(
                "/appointments",
                params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-02T00:00:00Z"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert resp.status_code == 403

    async def test_admin_unaffected_by_staff_scope(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get(
            "/appointments",
            params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-02T00:00:00Z"},
        )
        assert resp.status_code == 200
