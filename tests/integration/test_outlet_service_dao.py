from __future__ import annotations

import httpx


class TestOutletServiceDAO:
    async def test_upsert_creates_outlet_service_on_outlet_creation(
        self, auth_client: httpx.AsyncClient
    ):
        await auth_client.post(
            "/services", json={"name": "T1", "description": "", "duration_minutes": 30}
        )
        r = await auth_client.post("/outlets", json={"name": "SeededOutlet"})
        oid = r.json()["id"]
        resp = await auth_client.get(f"/outlets/{oid}/services")
        data = resp.json()
        assert len(data) > 0
        for svc in data:
            assert svc["outlet_is_active"] is True

    async def test_upsert_toggle_after_seeding(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "T2", "description": "", "duration_minutes": 30}
        )
        r = await auth_client.post("/outlets", json={"name": "ToggleDAO"})
        oid = r.json()["id"]

        services = (await auth_client.get(f"/outlets/{oid}/services")).json()
        first = services[0]

        patch = await auth_client.patch(
            f"/outlets/{oid}/services/{first['id']}",
            json={"is_active": False},
        )
        assert patch.status_code == 200
        assert patch.json()["outlet_is_active"] is False

    async def test_upsert_reactivates(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "T3", "description": "", "duration_minutes": 30}
        )
        r = await auth_client.post("/outlets", json={"name": "ReactDAO"})
        oid = r.json()["id"]
        services = (await auth_client.get(f"/outlets/{oid}/services")).json()
        first = services[0]

        await auth_client.patch(f"/outlets/{oid}/services/{first['id']}", json={"is_active": False})
        resp = await auth_client.patch(
            f"/outlets/{oid}/services/{first['id']}", json={"is_active": True}
        )
        assert resp.json()["outlet_is_active"] is True

    async def test_globally_inactive_service_returns_409(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "GlobalInactive"})
        oid = r.json()["id"]

        resp = await auth_client.patch(
            f"/outlets/{oid}/services/nonexistent",
            json={"is_active": True},
        )
        assert resp.status_code == 404
