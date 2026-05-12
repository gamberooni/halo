from __future__ import annotations


class TestCustomerMergeAPI:
    async def test_merge_preview_returns_counts(self, auth_client):
        payload = {"name": "Primary", "email": "m_p@example.com"}
        c1 = await auth_client.post("/customers", json=payload)
        c2 = await auth_client.post(
            "/customers", json={"name": "Linked", "email": "m_l@example.com"}
        )
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        resp = await auth_client.post(
            "/customers/merge/preview",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["primary"]["name"] == "Primary"
        assert data["linked"]["name"] == "Linked"

    async def test_merge_preview_bad_request(self, auth_client):
        resp = await auth_client.post(
            "/customers/merge/preview",
            json={"primary_id": "nonexistent", "linked_id": "also_nonexistent"},
        )
        assert resp.status_code == 404

    async def test_merge_execute_creates_link(self, auth_client):
        c1 = await auth_client.post("/customers", json={"name": "P", "email": "exec_p@example.com"})
        c2 = await auth_client.post("/customers", json={"name": "L", "email": "exec_l@example.com"})
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        resp = await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["primary_customer_id"] == c1_id
        assert data["linked_customer_id"] == c2_id

    async def test_merge_execute_self_link_fails(self, auth_client):
        c1 = await auth_client.post(
            "/customers", json={"name": "Self", "email": "self@example.com"}
        )
        c1_id = c1.json()["id"]

        resp = await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c1_id},
        )
        assert resp.status_code == 400

    async def test_merge_unlink(self, auth_client):
        c1 = await auth_client.post(
            "/customers", json={"name": "P", "email": "unlink_p@example.com"}
        )
        c2 = await auth_client.post(
            "/customers", json={"name": "L", "email": "unlink_l@example.com"}
        )
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )

        resp = await auth_client.delete(f"/customers/merge/{c2_id}")
        assert resp.status_code == 200
        assert resp.json()["status"] == "unlinked"

    async def test_get_linked_customers(self, auth_client):
        c1 = await auth_client.post("/customers", json={"name": "P", "email": "gl_p@example.com"})
        c2 = await auth_client.post("/customers", json={"name": "A1", "email": "gl_a1@example.com"})
        c3 = await auth_client.post("/customers", json={"name": "A2", "email": "gl_a2@example.com"})
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]
        c3_id = c3.json()["id"]

        await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )
        await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c3_id},
        )

        resp = await auth_client.get(f"/customers/{c1_id}/linked")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2

    async def test_merge_flag_and_suggestions(self, auth_client):
        c1 = await auth_client.post(
            "/customers", json={"name": "Alice", "email": "alice@example.com"}
        )
        c2 = await auth_client.post(
            "/customers", json={"name": "Alice W", "email": "alice.w@example.com"}
        )
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        flag_resp = await auth_client.post(
            "/customers/merge/flag",
            json={"primary_id": c1_id, "suspected_id": c2_id},
        )
        assert flag_resp.status_code == 200

        resp = await auth_client.get("/customers/merge/suggestions")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1

    async def test_list_customers_search(self, auth_client):
        await auth_client.post("/customers", json={"name": "John Smith", "email": "js@example.com"})
        await auth_client.post("/customers", json={"name": "Jane Doe", "email": "jd@example.com"})

        resp = await auth_client.get("/customers", params={"search": "Smith"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        assert any(r["name"] == "John Smith" for r in data)

    async def test_list_customers_search_by_email(self, auth_client):
        await auth_client.post(
            "/customers", json={"name": "Bob", "email": "bob.search@example.com"}
        )

        resp = await auth_client.get("/customers", params={"search": "bob.search@example.com"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        assert data[0]["name"] == "Bob"

    async def test_list_customers_search_no_results(self, auth_client):
        resp = await auth_client.get("/customers", params={"search": "NoSuchPerson"})
        assert resp.status_code == 200
        data = resp.json()
        assert data == []

    async def test_list_customers_with_linked_indicator(self, auth_client):
        c1 = await auth_client.post(
            "/customers", json={"name": "Primary", "email": "li_p@example.com"}
        )
        c2 = await auth_client.post(
            "/customers", json={"name": "Alias", "email": "li_a@example.com"}
        )
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )

        resp = await auth_client.get("/customers", params={"search": "Alias"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        alias_entry = next((r for r in data if r["name"] == "Alias"), None)
        assert alias_entry is not None
        assert alias_entry.get("linked_to") is not None
        assert alias_entry["linked_to"]["name"] == "Primary"


class TestCustomerAPILinkResolution:
    async def test_get_linked_customer_returns_primary(self, auth_client):
        c1 = await auth_client.post(
            "/customers", json={"name": "Primary", "email": "res_p@example.com"}
        )
        c2 = await auth_client.post(
            "/customers", json={"name": "Alias", "email": "res_a@example.com"}
        )
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )

        resp = await auth_client.get(f"/customers/{c2_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == c1_id
        assert data["name"] == "Primary"

    async def test_list_by_email_resolves_primary(self, auth_client):
        c1 = await auth_client.post(
            "/customers", json={"name": "Primary", "email": "le_p@example.com"}
        )
        c2 = await auth_client.post(
            "/customers", json={"name": "Alias", "email": "le_a@example.com"}
        )
        c1_id = c1.json()["id"]
        c2_id = c2.json()["id"]

        await auth_client.post(
            "/customers/merge/execute",
            json={"primary_id": c1_id, "linked_id": c2_id},
        )

        resp = await auth_client.get("/customers", params={"email": "le_a@example.com"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["id"] == c2_id
        assert data[0]["name"] == "Alias"
