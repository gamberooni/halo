from __future__ import annotations

import httpx


class TestOutletServiceAPI:
    async def test_list_returns_services_for_outlet(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "Test", "description": "T", "duration_minutes": 30}
        )
        r = await auth_client.post("/outlets", json={"name": "SvcOutlet"})
        outlet_id = r.json()["id"]

        resp = await auth_client.get(f"/outlets/{outlet_id}/services")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) > 0
        for svc in data:
            assert "id" in svc
            assert "name" in svc
            assert "outlet_is_active" in svc

    async def test_toggle_service_deactivates(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "S1", "description": "", "duration_minutes": 30}
        )
        r = await auth_client.post("/outlets", json={"name": "ToggleOutlet"})
        outlet_id = r.json()["id"]

        services = (await auth_client.get(f"/outlets/{outlet_id}/services")).json()
        first = services[0]

        resp = await auth_client.patch(
            f"/outlets/{outlet_id}/services/{first['id']}",
            json={"is_active": False},
        )
        assert resp.status_code == 200
        assert resp.json()["outlet_is_active"] is False

    async def test_toggle_service_reactivates(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "S2", "description": "", "duration_minutes": 30}
        )
        r = await auth_client.post("/outlets", json={"name": "ReactOutlet"})
        outlet_id = r.json()["id"]

        services = (await auth_client.get(f"/outlets/{outlet_id}/services")).json()
        first = services[0]

        await auth_client.patch(
            f"/outlets/{outlet_id}/services/{first['id']}",
            json={"is_active": False},
        )
        resp = await auth_client.patch(
            f"/outlets/{outlet_id}/services/{first['id']}",
            json={"is_active": True},
        )
        assert resp.status_code == 200
        assert resp.json()["outlet_is_active"] is True

    async def test_outlet_services_filtered_to_outlet(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "S3", "description": "", "duration_minutes": 30}
        )
        r1 = await auth_client.post("/outlets", json={"name": "A"})
        r2 = await auth_client.post("/outlets", json={"name": "B"})
        outlet1_id = r1.json()["id"]
        outlet2_id = r2.json()["id"]

        svc1 = (await auth_client.get(f"/outlets/{outlet1_id}/services")).json()
        svc2 = (await auth_client.get(f"/outlets/{outlet2_id}/services")).json()
        assert len(svc1) > 0
        assert len(svc2) > 0

        await auth_client.patch(
            f"/outlets/{outlet1_id}/services/{svc1[0]['id']}",
            json={"is_active": False},
        )
        updated_a = await auth_client.get(f"/outlets/{outlet1_id}/services")
        updated_b = await auth_client.get(f"/outlets/{outlet2_id}/services")
        assert updated_a.json()[0]["outlet_is_active"] is False
        assert updated_b.json()[0]["outlet_is_active"] is True
