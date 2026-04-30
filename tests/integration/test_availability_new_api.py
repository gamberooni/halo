from __future__ import annotations

import httpx
import pytest_asyncio


async def _create_employee(auth_client: httpx.AsyncClient, name: str, email: str) -> str:
    resp = await auth_client.post("/employees", json={"name": name, "email": email})
    assert resp.status_code == 201
    return resp.json()["id"]


class TestScheduleEndpoints:
    @pytest_asyncio.fixture
    async def emp_id(self, auth_client: httpx.AsyncClient) -> str:
        return await _create_employee(auth_client, "Test Emp", "test.emp@example.com")

    async def test_create_returns_201(self, auth_client: httpx.AsyncClient, emp_id: str):
        resp = await auth_client.post(
            "/availability/schedules",
            json={
                "employee_id": emp_id,
                "date": "2026-06-01",
                "start_time": "09:00",
                "end_time": "17:00",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["employee_id"] == emp_id
        assert body["date"] == "2026-06-01"
        assert body["start_time"] == "09:00"

    async def test_duplicate_returns_409(self, auth_client: httpx.AsyncClient, emp_id: str):
        payload = {
            "employee_id": emp_id,
            "date": "2026-06-01",
            "start_time": "10:00",
            "end_time": "14:00",
        }
        await auth_client.post("/availability/schedules", json=payload)
        resp = await auth_client.post("/availability/schedules", json=payload)
        assert resp.status_code == 409

    async def test_list_filters_by_date_range(self, auth_client: httpx.AsyncClient, emp_id: str):
        await auth_client.post(
            "/availability/schedules",
            json={
                "employee_id": emp_id,
                "date": "2026-06-01",
                "start_time": "09:00",
                "end_time": "13:00",
            },
        )
        await auth_client.post(
            "/availability/schedules",
            json={
                "employee_id": emp_id,
                "date": "2026-06-05",
                "start_time": "09:00",
                "end_time": "13:00",
            },
        )
        await auth_client.post(
            "/availability/schedules",
            json={
                "employee_id": emp_id,
                "date": "2026-06-10",
                "start_time": "09:00",
                "end_time": "13:00",
            },
        )

        resp = await auth_client.get(
            "/availability/schedules", params={"from": "2026-06-01", "to": "2026-06-07"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2

    async def test_delete_returns_204(self, auth_client: httpx.AsyncClient, emp_id: str):
        create_resp = await auth_client.post(
            "/availability/schedules",
            json={
                "employee_id": emp_id,
                "date": "2026-06-01",
                "start_time": "09:00",
                "end_time": "13:00",
            },
        )
        schedule_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"/availability/schedules/{schedule_id}")
        assert resp.status_code == 204

    async def test_delete_unknown_returns_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.delete("/availability/schedules/nonexistent")
        assert resp.status_code == 404


class TestOverrideEndpoints:
    @pytest_asyncio.fixture
    async def emp_id(self, auth_client: httpx.AsyncClient) -> str:
        return await _create_employee(auth_client, "Override Emp", "override@example.com")

    async def test_create_day_off_returns_201(self, auth_client: httpx.AsyncClient, emp_id: str):
        resp = await auth_client.post(
            "/availability/overrides",
            json={
                "employee_id": emp_id,
                "date": "2026-06-03",
                "is_day_off": True,
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["is_day_off"] is True

    async def test_create_partial_window_returns_201(
        self, auth_client: httpx.AsyncClient, emp_id: str
    ):
        resp = await auth_client.post(
            "/availability/overrides",
            json={
                "employee_id": emp_id,
                "date": "2026-06-04",
                "is_day_off": False,
                "start_time": "13:00",
                "end_time": "17:00",
            },
        )
        assert resp.status_code == 201

    async def test_partial_without_times_returns_422(
        self, auth_client: httpx.AsyncClient, emp_id: str
    ):
        resp = await auth_client.post(
            "/availability/overrides",
            json={
                "employee_id": emp_id,
                "date": "2026-06-04",
                "is_day_off": False,
            },
        )
        assert resp.status_code == 422

    async def test_duplicate_employee_date_returns_409(
        self, auth_client: httpx.AsyncClient, emp_id: str
    ):
        payload = {
            "employee_id": emp_id,
            "date": "2026-06-03",
            "is_day_off": True,
        }
        await auth_client.post("/availability/overrides", json=payload)
        resp = await auth_client.post("/availability/overrides", json=payload)
        assert resp.status_code == 409

    async def test_list_filters_by_date_range(self, auth_client: httpx.AsyncClient, emp_id: str):
        await auth_client.post(
            "/availability/overrides",
            json={"employee_id": emp_id, "date": "2026-06-01", "is_day_off": True},
        )
        await auth_client.post(
            "/availability/overrides",
            json={"employee_id": emp_id, "date": "2026-06-10", "is_day_off": True},
        )

        resp = await auth_client.get(
            "/availability/overrides", params={"from": "2026-06-01", "to": "2026-06-07"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1

    async def test_delete_returns_204(self, auth_client: httpx.AsyncClient, emp_id: str):
        create_resp = await auth_client.post(
            "/availability/overrides",
            json={"employee_id": emp_id, "date": "2026-06-03", "is_day_off": True},
        )
        override_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"/availability/overrides/{override_id}")
        assert resp.status_code == 204

    async def test_delete_unknown_returns_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.delete("/availability/overrides/nonexistent")
        assert resp.status_code == 404


class TestCalendarEndpoint:
    @pytest_asyncio.fixture
    async def emp_id(self, auth_client: httpx.AsyncClient) -> str:
        return await _create_employee(auth_client, "Calendar Emp", "calendar@example.com")

    async def test_returns_blocks_for_range(self, auth_client: httpx.AsyncClient, emp_id: str):
        resp = await auth_client.get(
            "/availability/calendar",
            params={"from": "2026-06-01", "to": "2026-06-07", "employee_id": emp_id},
        )
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_override_block_has_correct_type_and_is_day_off(
        self, auth_client: httpx.AsyncClient, emp_id: str
    ):
        await auth_client.post(
            "/availability/overrides",
            json={"employee_id": emp_id, "date": "2026-06-03", "is_day_off": True},
        )
        resp = await auth_client.get(
            "/availability/calendar",
            params={"from": "2026-06-03", "to": "2026-06-03", "employee_id": emp_id},
        )
        assert resp.status_code == 200
        blocks = resp.json()
        assert len(blocks) == 1
        assert blocks[0]["type"] == "override"
        assert blocks[0]["is_day_off"] is True

    async def test_recurring_rule_fills_days_with_no_schedule(
        self, auth_client: httpx.AsyncClient, emp_id: str
    ):
        # 2026-06-05 is a Friday (weekday=4)
        await auth_client.post(
            "/availability/rules",
            json={
                "day_of_week": 4,
                "start_time": "09:00",
                "end_time": "17:00",
                "employee_id": emp_id,
            },
        )
        resp = await auth_client.get(
            "/availability/calendar",
            params={"from": "2026-06-05", "to": "2026-06-05", "employee_id": emp_id},
        )
        assert resp.status_code == 200
        blocks = resp.json()
        assert len(blocks) == 1
        assert blocks[0]["type"] == "rule"

    async def test_range_exceeds_42_days_returns_422(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get(
            "/availability/calendar", params={"from": "2026-01-01", "to": "2026-03-15"}
        )
        assert resp.status_code == 422
