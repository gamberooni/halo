from __future__ import annotations

import os

import httpx

TEST_DSN = os.getenv("TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test")


class TestEmployeeCRUD:
    async def test_create_returns_201(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post(
            "/employees", json={"name": "Alice", "email": "alice@example.com"}
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Alice"
        assert body["is_active"] is True

    async def test_list_employees(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/employees", json={"name": "Alice", "email": "a@example.com"}
        )
        await auth_client.post(
            "/employees", json={"name": "Bob", "email": "b@example.com"}
        )
        resp = await auth_client.get("/employees")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_get_employee_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get("/employees/nonexistent")
        assert resp.status_code == 404

    async def test_soft_delete_returns_updated_employee(
        self, auth_client: httpx.AsyncClient
    ):
        create_resp = await auth_client.post(
            "/employees", json={"name": "Temp", "email": "temp@example.com"}
        )
        emp_id = create_resp.json()["id"]
        del_resp = await auth_client.delete(f"/employees/{emp_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["is_active"] is False

    async def test_reactivate_employee(self, auth_client: httpx.AsyncClient):
        create_resp = await auth_client.post(
            "/employees", json={"name": "Revive", "email": "revive@example.com"}
        )
        emp_id = create_resp.json()["id"]
        await auth_client.delete(f"/employees/{emp_id}")
        react_resp = await auth_client.post(f"/employees/{emp_id}/reactivate")
        assert react_resp.status_code == 200
        assert react_resp.json()["is_active"] is True

    async def test_assign_and_unassign_service(self, auth_client: httpx.AsyncClient):
        emp_resp = await auth_client.post(
            "/employees", json={"name": "Alice", "email": "a@example.com"}
        )
        svc_resp = await auth_client.post(
            "/services", json={"name": "Haircut", "duration_minutes": 30}
        )
        emp_id = emp_resp.json()["id"]
        svc_id = svc_resp.json()["id"]

        assign_resp = await auth_client.post(f"/employees/{emp_id}/services/{svc_id}")
        assert assign_resp.status_code == 204

        get_resp = await auth_client.get(f"/employees/{emp_id}")
        assert svc_id in get_resp.json()["service_ids"]

        unassign_resp = await auth_client.delete(
            f"/employees/{emp_id}/services/{svc_id}"
        )
        assert unassign_resp.status_code == 204

        get_resp2 = await auth_client.get(f"/employees/{emp_id}")
        assert svc_id not in get_resp2.json()["service_ids"]


# ──────────────────────────────────────────────
# 8.17 — linked=true when active user exists, false when not
# 8.18 — linked=false when the only linked user is inactive
# ──────────────────────────────────────────────


class TestEmployeeLinked:
    async def test_linked_true_with_active_user(self, auth_client: httpx.AsyncClient):
        from booking_agent.domain.auth.models import User, UserRole
        from booking_agent.domain.auth.service import hash_password
        from booking_agent.infrastructure.database import Database

        db = Database(TEST_DSN)
        db.connect()

        emp_resp = await auth_client.post(
            "/employees", json={"name": "Alice", "email": "a@example.com"}
        )
        emp_id = emp_resp.json()["id"]

        from booking_agent.domain.auth.dao import UserDAO

        async with db.session() as session:
            dao = UserDAO(session)
            user = User.new(
                email="alice_user@example.com",
                password_hash=hash_password("pass"),
                role=UserRole.STAFF,
                employee_id=emp_id,
            )
            await dao.create(user)
        await db.close()

        list_resp = await auth_client.get("/employees")
        assert list_resp.status_code == 200
        employees = {e["id"]: e for e in list_resp.json()}
        assert employees[emp_id]["linked"] is True

    async def test_linked_false_without_user(self, auth_client: httpx.AsyncClient):
        emp_resp = await auth_client.post(
            "/employees", json={"name": "Bob", "email": "b@example.com"}
        )
        emp_id = emp_resp.json()["id"]

        list_resp = await auth_client.get("/employees")
        employees = {e["id"]: e for e in list_resp.json()}
        assert employees[emp_id]["linked"] is False

    async def test_linked_false_with_inactive_user(
        self, auth_client: httpx.AsyncClient
    ):
        from booking_agent.domain.auth.models import User, UserRole
        from booking_agent.domain.auth.service import hash_password
        from booking_agent.infrastructure.database import Database

        db = Database(TEST_DSN)
        db.connect()

        emp_resp = await auth_client.post(
            "/employees", json={"name": "Carol", "email": "c@example.com"}
        )
        emp_id = emp_resp.json()["id"]

        from booking_agent.domain.auth.dao import UserDAO

        async with db.session() as session:
            dao = UserDAO(session)
            user = User.new(
                email="carol_user@example.com",
                password_hash=hash_password("pass"),
                role=UserRole.STAFF,
                employee_id=emp_id,
            )
            await dao.create(user)
            await dao.deactivate(user.id)
        await db.close()

        list_resp = await auth_client.get("/employees")
        employees = {e["id"]: e for e in list_resp.json()}
        assert employees[emp_id]["linked"] is False
