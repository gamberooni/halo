from __future__ import annotations

import httpx


class TestAuthMe:
    async def test_returns_current_user(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get("/auth/me")
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "admin@example.com"
        assert data["role"] == "admin"
        assert data["id"]
        assert "outlet_ids" in data
        assert isinstance(data["outlet_ids"], list)

    async def test_requires_auth(self, client: httpx.AsyncClient):
        resp = await client.get("/auth/me")
        assert resp.status_code == 401
