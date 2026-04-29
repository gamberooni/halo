from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx


TZ = timezone(timedelta(hours=-4))


def _dt(hour: int, minute: int = 0, day: int = 28) -> datetime:
    return datetime(2026, 4, day, hour, minute, tzinfo=TZ)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


class TestCheckAvailability:
    async def test_no_rules_returns_empty(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get("/availability", params={"date": _iso(_dt(0))})
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_returns_correct_slots(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/availability/rules",
            json={
                "day_of_week": 1,
                "start_time": "09:00",
                "end_time": "17:00",
            },
        )
        resp = await auth_client.get(
            "/availability", params={"date": _iso(_dt(0, day=28))}
        )
        assert resp.status_code == 200
        slots = resp.json()
        assert len(slots) == 1
        assert slots[0]["start"].endswith("+00:00") or "T09:" in slots[0]["start"]


class TestAvailabilityRules:
    async def test_create_and_list(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post(
            "/availability/rules",
            json={
                "day_of_week": 0,
                "start_time": "09:00",
                "end_time": "17:00",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["day_of_week"] == 0
        assert body["start_time"] == "09:00"

        list_resp = await auth_client.get("/availability/rules")
        rules = list_resp.json()
        assert len(rules) == 1
        assert rules[0]["id"] == body["id"]

    async def test_delete_returns_204(self, auth_client: httpx.AsyncClient):
        create_resp = await auth_client.post(
            "/availability/rules",
            json={
                "day_of_week": 0,
                "start_time": "09:00",
                "end_time": "17:00",
            },
        )
        rule_id = create_resp.json()["id"]

        del_resp = await auth_client.delete(f"/availability/rules/{rule_id}")
        assert del_resp.status_code == 204

        list_resp = await auth_client.get("/availability/rules")
        assert list_resp.json() == []

    async def test_delete_unknown_returns_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.delete("/availability/rules/nonexistent")
        assert resp.status_code == 404
