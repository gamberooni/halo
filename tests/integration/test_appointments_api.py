from __future__ import annotations

import os

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx

from booking_agent.infrastructure.database import Database

TEST_DSN = os.getenv("TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test")

TZ = timezone(timedelta(hours=-4))


def _dt(hour: int, minute: int = 0, day: int = 28) -> datetime:
    return datetime(2026, 4, day, hour, minute, tzinfo=TZ)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


class TestCreateAppointment:
    async def test_create_returns_201(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post(
            "/appointments",
            json={
                "title": "Dentist",
                "start_time": _iso(_dt(14)),
                "end_time": _iso(_dt(15)),
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["title"] == "Dentist"
        assert body["status"] == "confirmed"
        assert body["dry_run"] is False

    async def test_create_conflict_returns_409(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/appointments",
            json={
                "title": "Existing",
                "start_time": _iso(_dt(14)),
                "end_time": _iso(_dt(15)),
            },
        )
        resp = await auth_client.post(
            "/appointments",
            json={
                "title": "New",
                "start_time": _iso(_dt(14, 30)),
                "end_time": _iso(_dt(15, 30)),
            },
        )
        assert resp.status_code == 409
        assert resp.json()["detail"]["code"] == "CONFLICT"

    async def test_create_dry_run_returns_200_no_record(
        self, auth_client: httpx.AsyncClient
    ):
        resp = await auth_client.post(
            "/appointments?dry_run=true",
            json={
                "title": "Standup",
                "start_time": _iso(_dt(10)),
                "end_time": _iso(_dt(10, 30)),
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["dry_run"] is True

        resp2 = await auth_client.get(
            "/appointments",
            params={
                "start_date": _iso(_dt(0)),
                "end_date": _iso(_dt(23, 59)),
            },
        )
        assert resp2.json()["appointments"] == []


class TestListAppointments:
    async def test_list_returns_appointments_in_range(
        self, auth_client: httpx.AsyncClient
    ):
        await auth_client.post(
            "/appointments",
            json={
                "title": "A",
                "start_time": _iso(_dt(9)),
                "end_time": _iso(_dt(10)),
            },
        )
        await auth_client.post(
            "/appointments",
            json={
                "title": "B",
                "start_time": _iso(_dt(14, day=29)),
                "end_time": _iso(_dt(15, day=29)),
            },
        )
        resp = await auth_client.get(
            "/appointments",
            params={
                "start_date": _iso(_dt(0)),
                "end_date": _iso(_dt(23, 59)),
            },
        )
        body = resp.json()
        assert len(body["appointments"]) == 1
        assert body["appointments"][0]["title"] == "A"


class TestCancelAppointment:
    async def test_cancel_returns_200(self, auth_client: httpx.AsyncClient):
        create_resp = await auth_client.post(
            "/appointments",
            json={
                "title": "Meeting",
                "start_time": _iso(_dt(10)),
                "end_time": _iso(_dt(11)),
            },
        )
        appt_id = create_resp.json()["id"]

        resp = await auth_client.delete(f"/appointments/{appt_id}")
        assert resp.status_code == 200
        assert resp.json()["status"] == "cancelled"

    async def test_cancel_unknown_returns_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.delete("/appointments/nonexistent")
        assert resp.status_code == 404


# ──────────────────────────────────────────────
# 8.20 — staff with staff_see_all=False sees only own appointments
# 8.21 — staff with staff_see_all=True sees all appointments
# ──────────────────────────────────────────────


class TestAppointmentVisibility:
    async def _setup(self, db: Database) -> tuple[str, str, str]:
        """Create two employees, link a staff user to emp1, return emp1_id, emp2_id, staff_token."""  # noqa: E501
        from booking_agent.domain.auth.models import User, UserRole
        from booking_agent.domain.auth.service import hash_password, AuthService
        from booking_agent.domain.auth.dao import UserDAO
        from booking_agent.domain.employees.dao import EmployeeDAO
        from booking_agent.domain.employees.models import Employee

        async with db.session() as session:
            emp_dao = EmployeeDAO(session)
            emp1 = Employee.new(name="Alice", email="alice@salon.com")
            emp2 = Employee.new(name="Bob", email="bob@salon.com")
            await emp_dao.create(emp1)
            await emp_dao.create(emp2)

            user_dao = UserDAO(session)
            user = User.new(
                email="staff@example.com",
                password_hash=hash_password("pass"),
                role=UserRole.STAFF,
                employee_id=emp1.id,
            )
            await user_dao.create(user)
            auth_svc = AuthService(session)
            token = auth_svc.create_access_token(user)

        return emp1.id, emp2.id, token

    async def test_staff_sees_only_own_when_flag_false(
        self, auth_client: httpx.AsyncClient
    ):
        db = Database(TEST_DSN)
        db.connect()
        emp1_id, emp2_id, staff_token = await self._setup(db)
        await db.close()

        # Create one appointment per employee
        await auth_client.post(
            "/appointments",
            json={
                "title": "Alice appt",
                "start_time": _iso(_dt(9)),
                "end_time": _iso(_dt(10)),
                "employee_id": emp1_id,
            },
        )
        await auth_client.post(
            "/appointments",
            json={
                "title": "Bob appt",
                "start_time": _iso(_dt(11)),
                "end_time": _iso(_dt(12)),
                "employee_id": emp2_id,
            },
        )

        params = {"start_date": _iso(_dt(0)), "end_date": _iso(_dt(23, 59))}

        with patch("booking_agent.api.routes.appointments.settings") as mock_settings:
            mock_settings.auth.staff_see_all_appointments = False
            resp = await auth_client.get(
                "/appointments",
                params=params,
                headers={"Authorization": f"Bearer {staff_token}"},
            )

        body = resp.json()
        titles = [a["title"] for a in body["appointments"]]
        assert "Alice appt" in titles
        assert "Bob appt" not in titles

    async def test_staff_sees_all_when_flag_true(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        emp1_id, emp2_id, staff_token = await self._setup(db)
        await db.close()

        await auth_client.post(
            "/appointments",
            json={
                "title": "Alice appt",
                "start_time": _iso(_dt(9)),
                "end_time": _iso(_dt(10)),
                "employee_id": emp1_id,
            },
        )
        await auth_client.post(
            "/appointments",
            json={
                "title": "Bob appt",
                "start_time": _iso(_dt(11)),
                "end_time": _iso(_dt(12)),
                "employee_id": emp2_id,
            },
        )

        params = {"start_date": _iso(_dt(0)), "end_date": _iso(_dt(23, 59))}

        # Default settings has staff_see_all_appointments=True
        resp = await auth_client.get(
            "/appointments",
            params=params,
            headers={"Authorization": f"Bearer {staff_token}"},
        )
        body = resp.json()
        titles = [a["title"] for a in body["appointments"]]
        assert "Alice appt" in titles
        assert "Bob appt" in titles
