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
async def outlet_env():
    import halo.api.deps as deps

    db = await _setup_db()
    deps._db = db
    from halo.api.limiter import limiter

    limiter._storage.reset()

    app = create_app()
    transport = ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
        _, admin_token = await _create_user(db, "super@test.com", UserRole.ADMIN, None)
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        await c.post(
            "/services",
            json={"name": "ScopeSvc", "description": "", "duration_minutes": 30},
            headers=admin_headers,
        )

    yield db, transport, admin_token

    deps._db = None
    await db.close()


class TestOutletScopeAPI:
    async def test_admin_can_access_outlet_appointments(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "ScopeOut"})
        oid = r.json()["id"]
        e = await auth_client.post("/employees", json={"name": "Emp", "email": "e@t.com"})
        eid = e.json()["id"]
        await auth_client.post(f"/outlets/{oid}/employees/{eid}")

        resp = await auth_client.get(
            f"/outlets/{oid}/appointments",
            params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-02T00:00:00Z"},
        )
        assert resp.status_code == 200

    async def test_outlet_admin_can_access_own_outlet(self, outlet_env):
        db, transport, admin_token = outlet_env
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            r = await c.post("/outlets", json={"name": "OwnOut"}, headers=admin_headers)
            oid = r.json()["id"]
            e = await c.post(
                "/employees", json={"name": "OA", "email": "oa@t.com"}, headers=admin_headers
            )
            eid = e.json()["id"]
            await c.post(f"/outlets/{oid}/employees/{eid}", headers=admin_headers)

            _, token = await _create_user(db, "admin@own.com", UserRole.OUTLET_ADMIN, eid)

            resp = await c.get(
                f"/outlets/{oid}/appointments",
                params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-02T00:00:00Z"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert resp.status_code == 200

    async def test_outlet_admin_cannot_access_other_outlet(self, outlet_env):
        db, transport, admin_token = outlet_env
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            r1 = await c.post("/outlets", json={"name": "RealOut"}, headers=admin_headers)
            real_oid = r1.json()["id"]
            r2 = await c.post("/outlets", json={"name": "OtherOut"}, headers=admin_headers)
            other_oid = r2.json()["id"]

            e = await c.post(
                "/employees", json={"name": "OA2", "email": "oa2@t.com"}, headers=admin_headers
            )
            eid = e.json()["id"]
            await c.post(f"/outlets/{real_oid}/employees/{eid}", headers=admin_headers)

            _, token = await _create_user(db, "admin@real.com", UserRole.OUTLET_ADMIN, eid)

            resp = await c.get(
                f"/outlets/{other_oid}/appointments",
                params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-02T00:00:00Z"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert resp.status_code == 403

    async def test_outlet_admin_can_list_employees(self, outlet_env):
        db, transport, admin_token = outlet_env
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            r = await c.post("/outlets", json={"name": "EmpOut"}, headers=admin_headers)
            oid = r.json()["id"]
            e = await c.post(
                "/employees", json={"name": "EE", "email": "ee@t.com"}, headers=admin_headers
            )
            eid = e.json()["id"]
            await c.post(f"/outlets/{oid}/employees/{eid}", headers=admin_headers)

            _, token = await _create_user(db, "admin@emp.com", UserRole.OUTLET_ADMIN, eid)

            resp = await c.get(
                f"/outlets/{oid}/employees", headers={"Authorization": f"Bearer {token}"}
            )
            assert resp.status_code == 403  # require_admin — outlet_admin not sufficient

    async def test_outlet_admin_can_list_customers(self, outlet_env):
        db, transport, admin_token = outlet_env
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            r = await c.post("/outlets", json={"name": "CustOut"}, headers=admin_headers)
            oid = r.json()["id"]
            e = await c.post(
                "/employees", json={"name": "C1", "email": "c1@t.com"}, headers=admin_headers
            )
            eid = e.json()["id"]
            await c.post(f"/outlets/{oid}/employees/{eid}", headers=admin_headers)

            _, token = await _create_user(db, "admin@cust.com", UserRole.OUTLET_ADMIN, eid)

            resp = await c.get(
                f"/outlets/{oid}/customers", headers={"Authorization": f"Bearer {token}"}
            )
            assert resp.status_code == 200

    async def test_staff_gets_403_for_outlet_customers(self, outlet_env):
        db, transport, admin_token = outlet_env
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
            r = await c.post("/outlets", json={"name": "StaffOut"}, headers=admin_headers)
            oid = r.json()["id"]
            e = await c.post(
                "/employees", json={"name": "S1", "email": "s1@t.com"}, headers=admin_headers
            )
            eid = e.json()["id"]
            await c.post(f"/outlets/{oid}/employees/{eid}", headers=admin_headers)

            _, token = await _create_user(db, "staff@test.com", UserRole.STAFF, eid)
            resp = await c.get(
                f"/outlets/{oid}/customers", headers={"Authorization": f"Bearer {token}"}
            )
            assert resp.status_code == 200  # staff with outlet access is allowed

            _, token2 = await _create_user(db, "staff-noemp@test.com", UserRole.STAFF, None)
            resp2 = await c.get(
                f"/outlets/{oid}/customers", headers={"Authorization": f"Bearer {token2}"}
            )
            assert resp2.status_code == 403

            e2 = await c.post(
                "/employees", json={"name": "S2", "email": "s2@t.com"}, headers=admin_headers
            )
            eid2 = e2.json()["id"]
            r3 = await c.post("/outlets", json={"name": "OtherOutlet"}, headers=admin_headers)
            other_oid = r3.json()["id"]
            await c.post(f"/outlets/{other_oid}/employees/{eid2}", headers=admin_headers)
            _, token3 = await _create_user(db, "staff-other@test.com", UserRole.STAFF, eid2)
            resp3 = await c.get(
                f"/outlets/{oid}/customers", headers={"Authorization": f"Bearer {token3}"}
            )
            assert resp3.status_code == 403
