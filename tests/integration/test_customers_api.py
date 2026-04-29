from __future__ import annotations

import httpx


class TestCustomerCRUD:
    async def test_create_returns_201(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post(
            "/customers",
            json={
                "name": "Alice",
                "email": "alice@example.com",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Alice"
        assert body["is_active"] is True

    async def test_list_excludes_inactive(self, auth_client: httpx.AsyncClient):
        await auth_client.post(
            "/customers", json={"name": "A", "email": "a@example.com"}
        )
        resp2 = await auth_client.post(
            "/customers", json={"name": "B", "email": "b@example.com"}
        )
        b_id = resp2.json()["id"]
        await auth_client.delete(f"/customers/{b_id}")

        resp = await auth_client.get("/customers")
        ids = [c["id"] for c in resp.json()]
        assert b_id not in ids

    async def test_soft_delete_returns_updated_customer(
        self, auth_client: httpx.AsyncClient
    ):
        create_resp = await auth_client.post(
            "/customers", json={"name": "C", "email": "c@example.com"}
        )
        c_id = create_resp.json()["id"]
        del_resp = await auth_client.delete(f"/customers/{c_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["is_active"] is False

    async def test_reactivate(self, auth_client: httpx.AsyncClient):
        create_resp = await auth_client.post(
            "/customers", json={"name": "D", "email": "d@example.com"}
        )
        c_id = create_resp.json()["id"]
        await auth_client.delete(f"/customers/{c_id}")
        react_resp = await auth_client.post(f"/customers/{c_id}/reactivate")
        assert react_resp.status_code == 200
        assert react_resp.json()["is_active"] is True

    async def test_get_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get("/customers/nonexistent")
        assert resp.status_code == 404
