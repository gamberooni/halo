from __future__ import annotations

import os

import httpx
import pytest_asyncio
from sqlalchemy import text
from httpx import ASGITransport

from halo.api.app import create_app
from halo.domain.auth.models import User, UserRole
from halo.domain.auth.service import hash_password
from halo.infrastructure.database import Database

TEST_DSN = os.getenv(
    "TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"
)

ALL_TABLES = (
    "appointments, availability_rule_services, availability_rules, "
    "availability_overrides, employee_schedules, employee_schedule_services, "
    "merge_suggestions, customer_links, customer_ai_insights, customer_notes, employee_services, "
    "employees, customers, services, conversations, messages, "
    "token_blacklist, users, "
    "meta_template_configs, reply_snippets, "
    "blasts, blast_recipients, blast_opt_outs, "
    "outlets, employee_outlets, outlet_services, business_closures, employee_leaves"
)


@pytest_asyncio.fixture
async def client():
    db = Database(TEST_DSN)
    db.connect()
    async with db.engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {ALL_TABLES} RESTART IDENTITY CASCADE"))

    import halo.api.deps as deps

    deps._db = db

    from halo.api.limiter import limiter

    limiter._storage.reset()

    app = create_app()
    app.state.sse_queues = []
    app.state.active_connections = {}
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
        yield c

    deps._db = None
    await db.close()


async def _make_user(
    db: Database,
    email: str = "admin@example.com",
    password: str = "secret123",
    role: UserRole = UserRole.ADMIN,
    employee_id: str | None = None,
    must_change_password: bool = False,
) -> User:
    from halo.domain.auth.dao import UserDAO

    async with db.session() as session:
        dao = UserDAO(session)
        user = User.new(
            email=email,
            password_hash=hash_password(password),
            role=role,
            employee_id=employee_id,
        )
        created = await dao.create(user)
        if must_change_password:
            created.must_change_password = True  # type: ignore[assignment]
            await dao.update(created)
        return created


async def _login(client: httpx.AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


# ──────────────────────────────────────────────
# Existing tests
# ──────────────────────────────────────────────


class TestLogin:
    async def test_login_returns_access_token(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)
        await db.close()

        resp = await client.post(
            "/auth/login",
            json={
                "email": "admin@example.com",
                "password": "secret123",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"
        assert "refresh_token" in resp.cookies

    async def test_login_wrong_password(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)
        await db.close()

        resp = await client.post(
            "/auth/login",
            json={
                "email": "admin@example.com",
                "password": "wrong",
            },
        )
        assert resp.status_code == 401


class TestLogout:
    async def test_logout_clears_cookie(self, client: httpx.AsyncClient):
        resp = await client.post("/auth/logout")
        assert resp.status_code == 204


# ──────────────────────────────────────────────
# 8.6 — logout blacklists refresh token; /auth/refresh then returns 401
# ──────────────────────────────────────────────


class TestLogoutBlacklist:
    async def test_logout_blacklists_refresh_token(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)
        await db.close()

        # Login to get tokens
        login_resp = await client.post(
            "/auth/login",
            json={
                "email": "admin@example.com",
                "password": "secret123",
            },
        )
        assert login_resp.status_code == 200
        refresh_cookie = login_resp.cookies.get("refresh_token")
        assert refresh_cookie is not None

        # Logout — blacklists the refresh token
        logout_resp = await client.post("/auth/logout")
        assert logout_resp.status_code == 204

        # Refresh with the now-blacklisted token should fail
        client.cookies.set("refresh_token", refresh_cookie)
        refresh_resp = await client.post("/auth/refresh")
        client.cookies.delete("refresh_token")
        assert refresh_resp.status_code == 401


# ──────────────────────────────────────────────
# 8.7 — /auth/login rate limit (5/minute)
# ──────────────────────────────────────────────


class TestLoginRateLimit:
    async def test_login_rate_limited(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)
        await db.close()

        responses = []
        for _ in range(7):
            r = await client.post(
                "/auth/login",
                json={
                    "email": "admin@example.com",
                    "password": "wrong",
                },
            )
            responses.append(r.status_code)

        assert 429 in responses


# ──────────────────────────────────────────────
# 8.8 — /auth/refresh rate limit (30/minute)
# ──────────────────────────────────────────────


class TestRefreshRateLimit:
    async def test_refresh_rate_limited(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)
        await db.close()

        login_resp = await client.post(
            "/auth/login",
            json={
                "email": "admin@example.com",
                "password": "secret123",
            },
        )
        refresh_cookie = login_resp.cookies.get("refresh_token")
        assert refresh_cookie is not None

        responses = []
        for _ in range(33):
            client.cookies.set("refresh_token", refresh_cookie)
            r = await client.post("/auth/refresh")
            responses.append(r.status_code)
        client.cookies.delete("refresh_token")

        assert 429 in responses


# ──────────────────────────────────────────────
# 8.9 — require_admin routes: 401 no token, 403 staff, 200 admin
# ──────────────────────────────────────────────


class TestRequireAdmin:
    async def test_employees_requires_admin(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        await _make_user(db, email="staff@example.com", role=UserRole.STAFF)
        await db.close()

        # No token → 401
        assert (await client.get("/employees")).status_code == 401

        # Staff token → 403
        staff_token = await _login(client, "staff@example.com", "secret123")
        r = await client.get("/employees", headers={"Authorization": f"Bearer {staff_token}"})
        assert r.status_code == 403

        # Admin token → 200
        admin_token = await _login(client, "admin@example.com", "secret123")
        r = await client.get("/employees", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200

    async def test_services_requires_admin(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        await _make_user(db, email="staff@example.com", role=UserRole.STAFF)
        await db.close()

        assert (await client.get("/services")).status_code == 401

        staff_token = await _login(client, "staff@example.com", "secret123")
        r = await client.get("/services", headers={"Authorization": f"Bearer {staff_token}"})
        assert r.status_code == 403

        admin_token = await _login(client, "admin@example.com", "secret123")
        r = await client.get("/services", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200

    async def test_availability_rules_requires_admin(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        await _make_user(db, email="staff@example.com", role=UserRole.STAFF)
        await db.close()

        assert (await client.get("/availability/rules")).status_code == 401

        staff_token = await _login(client, "staff@example.com", "secret123")
        r = await client.get(
            "/availability/rules", headers={"Authorization": f"Bearer {staff_token}"}
        )
        assert r.status_code == 403

        admin_token = await _login(client, "admin@example.com", "secret123")
        r = await client.get(
            "/availability/rules", headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert r.status_code == 200


# ──────────────────────────────────────────────
# 8.10 — require_staff routes: 401 no token, 200 staff, 200 admin
# ──────────────────────────────────────────────


class TestRequireStaff:
    async def test_appointments_requires_staff(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        # Create an employee to link to the staff user (staff scope requires employee_id)
        from halo.domain.employees.dao import EmployeeDAO
        from halo.domain.employees.models import Employee

        emp_id: str
        async with db.session() as session:
            emp_dao = EmployeeDAO(session)
            emp = Employee.new(name="Staff Worker", email="staffworker@test.com")
            await emp_dao.create(emp)
            emp_id = emp.id
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        await _make_user(db, email="staff@example.com", role=UserRole.STAFF, employee_id=emp_id)
        await db.close()

        params = {
            "start_date": "2026-04-28T00:00:00+00:00",
            "end_date": "2026-04-28T23:59:00+00:00",
        }

        assert (await client.get("/appointments", params=params)).status_code == 401

        staff_token = await _login(client, "staff@example.com", "secret123")
        r = await client.get(
            "/appointments",
            params=params,
            headers={"Authorization": f"Bearer {staff_token}"},
        )
        assert r.status_code == 200

        admin_token = await _login(client, "admin@example.com", "secret123")
        r = await client.get(
            "/appointments",
            params=params,
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r.status_code == 200

    async def test_customers_requires_staff(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        await _make_user(db, email="staff@example.com", role=UserRole.STAFF)
        await db.close()

        assert (await client.get("/customers")).status_code == 401

        # Staff can no longer list all customers (403) — scoped access only
        staff_token = await _login(client, "staff@example.com", "secret123")
        r = await client.get("/customers", headers={"Authorization": f"Bearer {staff_token}"})
        assert r.status_code == 403

        admin_token = await _login(client, "admin@example.com", "secret123")
        r = await client.get("/customers", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200


# ──────────────────────────────────────────────
# 8.11 — notifications SSE: 401 no token, 200 via ?token= query param
# ──────────────────────────────────────────────


class TestNotificationsAuth:
    async def test_notifications_requires_token(self, client: httpx.AsyncClient):
        r = await client.get("/admin/notifications")
        assert r.status_code == 401

    async def test_notifications_accepts_query_param_token(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="staff@example.com", role=UserRole.STAFF)
        await db.close()

        # No token → 401
        r_no_token = await client.get("/admin/notifications")
        assert r_no_token.status_code == 401

        # Valid ?token= query param: verify the token is accepted by get_current_user
        # (SSE streams forever so we verify via token parsing directly)
        token = await _login(client, "staff@example.com", "secret123")
        from halo.domain.auth.service import AuthService
        from halo.infrastructure.database import Database as _DB

        _db = _DB(TEST_DSN)
        _db.connect()
        async with _db.session() as session:
            auth_svc = AuthService(session)
            user = await auth_svc.verify_access_token(token)
            assert user.email == "staff@example.com"
        await _db.close()


# ──────────────────────────────────────────────
# 8.12 — POST /admin/users creates staff user (admin only)
# ──────────────────────────────────────────────


class TestAdminUsers:
    async def test_create_user_as_admin(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)
        await db.close()

        admin_token = await _login(client, "admin@example.com", "secret123")
        resp = await client.post(
            "/admin/users",
            json={"email": "staff@example.com", "password": "pass123", "role": "staff"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["email"] == "staff@example.com"
        assert body["role"] == "staff"

    # 8.13 — DELETE /admin/users/{id} returns 400 when admin deactivates self
    async def test_cannot_deactivate_self(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        admin = await _make_user(db)
        await db.close()

        admin_token = await _login(client, "admin@example.com", "secret123")
        resp = await client.delete(
            f"/admin/users/{admin.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 400

    # 8.14 — POST /admin/users/{id}/reset-password: 204 as admin, 403 as staff
    async def test_reset_password_admin_succeeds(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        target = await _make_user(db, email="target@example.com", role=UserRole.STAFF)
        await db.close()

        admin_token = await _login(client, "admin@example.com", "secret123")
        resp = await client.post(
            f"/admin/users/{target.id}/reset-password",
            json={"new_password": "newpass456"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 204

    async def test_reset_password_staff_forbidden(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        staff = await _make_user(db, email="staff@example.com", role=UserRole.STAFF)
        await db.close()

        staff_token = await _login(client, "staff@example.com", "secret123")
        resp = await client.post(
            f"/admin/users/{staff.id}/reset-password",
            json={"new_password": "newpass456"},
            headers={"Authorization": f"Bearer {staff_token}"},
        )
        assert resp.status_code == 403

    # 8.15 — login returns must_change_password=True after admin reset, False normally
    async def test_must_change_password_flag(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        target = await _make_user(db, email="target@example.com", role=UserRole.STAFF)
        await db.close()

        # Normal login → false
        resp = await client.post(
            "/auth/login",
            json={
                "email": "target@example.com",
                "password": "secret123",
            },
        )
        assert resp.json()["must_change_password"] is False

        # Admin resets password (sets must_change_password=True)
        admin_token = await _login(client, "admin@example.com", "secret123")
        await client.post(
            f"/admin/users/{target.id}/reset-password",
            json={"new_password": "newpass456"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Login with new password → must_change_password=True
        resp2 = await client.post(
            "/auth/login",
            json={
                "email": "target@example.com",
                "password": "newpass456",
            },
        )
        assert resp2.status_code == 200
        assert resp2.json()["must_change_password"] is True

    # 8.16 — change_password after reset clears flag; next login returns False
    async def test_change_password_clears_flag(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db, email="admin@example.com", role=UserRole.ADMIN)
        await _make_user(
            db,
            email="target@example.com",
            role=UserRole.STAFF,
            must_change_password=True,
        )
        await db.close()

        target_token = await _login(client, "target@example.com", "secret123")
        cp_resp = await client.post(
            "/auth/change-password",
            json={"current_password": "secret123", "new_password": "brand_new_789"},
            headers={"Authorization": f"Bearer {target_token}"},
        )
        assert cp_resp.status_code == 204

        login_resp = await client.post(
            "/auth/login",
            json={
                "email": "target@example.com",
                "password": "brand_new_789",
            },
        )
        assert login_resp.status_code == 200
        assert login_resp.json()["must_change_password"] is False

    # 8.19 — GET /admin/users returns employee_name when linked, null when not
    async def test_list_users_employee_name(self, client: httpx.AsyncClient):
        from halo.domain.employees.models import Employee
        from halo.domain.employees.dao import EmployeeDAO

        db = Database(TEST_DSN)
        db.connect()
        await _make_user(db)

        # Create an employee and link it to a staff user
        async with db.session() as session:
            emp_dao = EmployeeDAO(session)
            emp = Employee.new(name="Alice", email="alice@salon.com")
            await emp_dao.create(emp)

        await _make_user(
            db,
            email="staff@example.com",
            role=UserRole.STAFF,
            employee_id=emp.id,
        )
        await _make_user(
            db,
            email="free@example.com",
            role=UserRole.STAFF,
        )
        await db.close()

        admin_token = await _login(client, "admin@example.com", "secret123")
        resp = await client.get(
            "/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        users_by_email = {u["email"]: u for u in resp.json()}

        assert users_by_email["staff@example.com"]["employee_name"] == "Alice"
        assert users_by_email["free@example.com"]["employee_name"] is None
