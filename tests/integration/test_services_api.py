from __future__ import annotations

import httpx


class TestServiceCRUD:
    async def test_create_returns_201(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post(
            "/services", json={"name": "Haircut", "duration_minutes": 30}
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Haircut"
        assert body["duration_minutes"] == 30

    async def test_zero_duration_returns_422(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post(
            "/services", json={"name": "Invalid", "duration_minutes": 0}
        )
        assert resp.status_code == 422

    async def test_list_services(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/services", json={"name": "Haircut", "duration_minutes": 30}
        )
        await auth_client.post(
            "/services", json={"name": "Massage", "duration_minutes": 60}
        )
        resp = await auth_client.get("/services")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_get_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get("/services/nonexistent")
        assert resp.status_code == 404

    async def test_update_service(self, auth_client: httpx.AsyncClient):
        create_resp = await auth_client.post(
            "/services", json={"name": "Old", "duration_minutes": 30}
        )
        svc_id = create_resp.json()["id"]
        patch_resp = await auth_client.patch(
            f"/services/{svc_id}", json={"name": "New", "duration_minutes": 45}
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["name"] == "New"
        assert patch_resp.json()["duration_minutes"] == 45

    async def test_delete_service(self, auth_client: httpx.AsyncClient):
        create_resp = await auth_client.post(
            "/services", json={"name": "Temp", "duration_minutes": 30}
        )
        svc_id = create_resp.json()["id"]
        del_resp = await auth_client.delete(f"/services/{svc_id}")
        assert del_resp.status_code == 204
