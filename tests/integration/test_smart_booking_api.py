from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx

TZ = timezone(timedelta(hours=8))


def _dt(hour: int, day: int = 28) -> str:
    return datetime(2026, 4, day, hour, 0, tzinfo=TZ).isoformat()


class TestSmartBookingAPI:
    async def test_returns_eligible_employees(self, auth_client: httpx.AsyncClient):
        emp_resp = await auth_client.post(
            "/employees", json={"name": "Alice", "email": "a@example.com"}
        )
        svc_resp = await auth_client.post(
            "/services", json={"name": "Haircut", "duration_minutes": 30}
        )
        emp_id = emp_resp.json()["id"]
        svc_id = svc_resp.json()["id"]

        await auth_client.post(f"/employees/{emp_id}/services/{svc_id}")
        await auth_client.post(
            "/availability/rules",
            json={
                "day_of_week": 1,
                "start_time": "09:00",
                "end_time": "17:00",
                "employee_id": emp_id,
            },
        )

        resp = await auth_client.get(
            "/bookings/available", params={"service_id": svc_id, "date": _dt(0)}
        )
        assert resp.status_code == 200
        results = resp.json()
        assert len(results) == 1
        assert results[0]["employee"]["id"] == emp_id
        assert len(results[0]["slots"]) > 0

    async def test_unknown_service_returns_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get(
            "/bookings/available", params={"service_id": "nonexistent", "date": _dt(0)}
        )
        assert resp.status_code == 404

    async def test_no_employees_assigned_returns_empty(
        self, auth_client: httpx.AsyncClient
    ):
        svc_resp = await auth_client.post(
            "/services", json={"name": "Massage", "duration_minutes": 60}
        )
        svc_id = svc_resp.json()["id"]
        await auth_client.post(
            "/availability/rules",
            json={"day_of_week": 1, "start_time": "09:00", "end_time": "17:00"},
        )

        resp = await auth_client.get(
            "/bookings/available", params={"service_id": svc_id, "date": _dt(0)}
        )
        assert resp.status_code == 200
        assert resp.json() == []
