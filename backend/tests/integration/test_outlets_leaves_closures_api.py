from __future__ import annotations


import httpx


class TestOutletAPI:
    async def test_create_outlet_201(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.post("/outlets", json={"name": "City Branch"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "City Branch"
        assert data["is_active"] is True
        assert data["id"]

    async def test_duplicate_name_409(self, auth_client: httpx.AsyncClient):
        await auth_client.post("/outlets", json={"name": "Unique"})
        resp = await auth_client.post("/outlets", json={"name": "Unique"})
        assert resp.status_code == 409

    async def test_get_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.get("/outlets/nonexistent")
        assert resp.status_code == 404

    async def test_list_excludes_inactive(self, auth_client: httpx.AsyncClient):
        await auth_client.post("/outlets", json={"name": "Active"})
        r = await auth_client.post("/outlets", json={"name": "Inactive"})
        outlet_id = r.json()["id"]
        await auth_client.patch(f"/outlets/{outlet_id}", json={"is_active": False})

        resp = await auth_client.get("/outlets")
        assert resp.status_code == 200
        data = resp.json()
        names = {o["name"] for o in data}
        assert "Active" in names
        assert "Inactive" not in names

    async def test_patch_deactivates(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "ToDeactivate"})
        outlet_id = r.json()["id"]
        resp = await auth_client.patch(f"/outlets/{outlet_id}", json={"is_active": False})
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False

    async def test_patch_404(self, auth_client: httpx.AsyncClient):
        resp = await auth_client.patch("/outlets/nonexistent", json={"name": "X"})
        assert resp.status_code == 404


class TestEmployeeAssignmentAPI:
    async def test_assign_204(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Main"})
        outlet_id = r.json()["id"]
        e = await auth_client.post(
            "/employees", json={"name": "Worker", "email": "worker@test.com"}
        )
        emp_id = e.json()["id"]

        resp = await auth_client.post(f"/outlets/{outlet_id}/employees/{emp_id}")
        assert resp.status_code == 204

    async def test_assign_404_outlet(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "W2", "email": "w2@test.com"})
        emp_id = e.json()["id"]
        resp = await auth_client.post(f"/outlets/nonexistent/employees/{emp_id}")
        assert resp.status_code == 404

    async def test_assign_404_employee(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Main2"})
        outlet_id = r.json()["id"]
        resp = await auth_client.post(f"/outlets/{outlet_id}/employees/nonexistent")
        assert resp.status_code == 404

    async def test_unassign_204(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Main3"})
        outlet_id = r.json()["id"]
        e = await auth_client.post("/employees", json={"name": "W3", "email": "w3@test.com"})
        emp_id = e.json()["id"]
        await auth_client.post(f"/outlets/{outlet_id}/employees/{emp_id}")

        resp = await auth_client.delete(f"/outlets/{outlet_id}/employees/{emp_id}")
        assert resp.status_code == 204

    async def test_unassign_404(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Main4"})
        outlet_id = r.json()["id"]
        resp = await auth_client.delete(f"/outlets/{outlet_id}/employees/nonexistent")
        assert resp.status_code == 404


class TestClosureAPI:
    async def test_create_closure_201(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Out1"})
        outlet_id = r.json()["id"]

        resp = await auth_client.post(
            f"/outlets/{outlet_id}/closures",
            json={
                "from_datetime": "2026-12-25T00:00:00Z",
                "to_datetime": "2026-12-25T23:59:00Z",
                "name": "Christmas Day",
                "closure_type": "public_holiday",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Christmas Day"
        assert data["closure_type"] == "public_holiday"
        assert "2026-12-25" in data["from_datetime"]
        assert "2026-12-25" in data["to_datetime"]

    async def test_overlapping_dates_allowed(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Out2"})
        outlet_id = r.json()["id"]
        payload1 = {
            "from_datetime": "2026-12-24T00:00:00Z",
            "to_datetime": "2026-12-26T23:59:00Z",
            "name": "Christmas",
            "closure_type": "public_holiday",
        }
        r1 = await auth_client.post(f"/outlets/{outlet_id}/closures", json=payload1)
        assert r1.status_code == 201
        # Second closure overlapping same range is allowed (no unique constraint)
        payload2 = {
            "from_datetime": "2026-12-25T00:00:00Z",
            "to_datetime": "2026-12-27T23:59:00Z",
            "name": "Extended Holiday",
            "closure_type": "planned_closure",
        }
        r2 = await auth_client.post(f"/outlets/{outlet_id}/closures", json=payload2)
        assert r2.status_code == 201

    async def test_list_by_range(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Out3"})
        outlet_id = r.json()["id"]
        await auth_client.post(
            f"/outlets/{outlet_id}/closures",
            json={
                "from_datetime": "2026-12-24T00:00:00Z",
                "to_datetime": "2026-12-24T23:59:00Z",
                "name": "Christmas Eve",
                "closure_type": "planned_closure",
            },
        )
        await auth_client.post(
            f"/outlets/{outlet_id}/closures",
            json={
                "from_datetime": "2026-12-25T00:00:00Z",
                "to_datetime": "2026-12-25T23:59:00Z",
                "name": "Christmas Day",
                "closure_type": "public_holiday",
            },
        )

        resp = await auth_client.get(
            f"/outlets/{outlet_id}/closures",
            params={"from": "2026-12-24", "to": "2026-12-25"},
        )
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_delete_404(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "Out4"})
        outlet_id = r.json()["id"]
        resp = await auth_client.delete(f"/outlets/{outlet_id}/closures/nonexistent")
        assert resp.status_code == 404

    async def test_multi_day_closure_overlap_query(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "OverlapOut"})
        oid = r.json()["id"]
        await auth_client.post(
            f"/outlets/{oid}/closures",
            json={
                "from_datetime": "2026-07-01T00:00:00Z",
                "to_datetime": "2026-07-07T23:59:00Z",
                "name": "July Week",
                "closure_type": "planned_closure",
            },
        )

        resp_before = await auth_client.get(
            f"/outlets/{oid}/closures", params={"from": "2026-06-01", "to": "2026-06-15"}
        )
        assert len(resp_before.json()) == 0

        resp_partial = await auth_client.get(
            f"/outlets/{oid}/closures", params={"from": "2026-06-30", "to": "2026-07-02"}
        )
        assert len(resp_partial.json()) == 1

        resp_inside = await auth_client.get(
            f"/outlets/{oid}/closures", params={"from": "2026-07-03", "to": "2026-07-05"}
        )
        assert len(resp_inside.json()) == 1

        resp_exact = await auth_client.get(
            f"/outlets/{oid}/closures", params={"from": "2026-07-01", "to": "2026-07-07"}
        )
        assert len(resp_exact.json()) == 1

        resp_after = await auth_client.get(
            f"/outlets/{oid}/closures", params={"from": "2026-07-08", "to": "2026-07-15"}
        )
        assert len(resp_after.json()) == 0


class TestEmployeeLeaveAPI:
    async def test_create_leave_201(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "L1", "email": "l1@test.com"})
        emp_id = e.json()["id"]

        resp = await auth_client.post(
            f"/employees/{emp_id}/leave",
            json={
                "from_date": "2026-08-01",
                "to_date": "2026-08-14",
                "leave_type": "annual_leave",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["leave_type"] == "annual_leave"
        assert data["from_date"] == "2026-08-01"
        assert data["to_date"] == "2026-08-14"

    async def test_overlap_409(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "L2", "email": "l2@test.com"})
        emp_id = e.json()["id"]
        payload = {
            "from_date": "2026-08-01",
            "to_date": "2026-08-14",
            "leave_type": "annual_leave",
        }
        await auth_client.post(f"/employees/{emp_id}/leave", json=payload)
        payload2 = {
            "from_date": "2026-08-10",
            "to_date": "2026-08-20",
            "leave_type": "sick_leave",
        }
        resp = await auth_client.post(f"/employees/{emp_id}/leave", json=payload2)
        assert resp.status_code == 409

    async def test_invalid_date_range_422(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "L3", "email": "l3@test.com"})
        emp_id = e.json()["id"]
        resp = await auth_client.post(
            f"/employees/{emp_id}/leave",
            json={
                "from_date": "2026-08-10",
                "to_date": "2026-08-09",
                "leave_type": "other",
            },
        )
        assert resp.status_code == 422

    async def test_list_leave(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "L4", "email": "l4@test.com"})
        emp_id = e.json()["id"]
        await auth_client.post(
            f"/employees/{emp_id}/leave",
            json={
                "from_date": "2026-09-01",
                "to_date": "2026-09-05",
                "leave_type": "sick_leave",
            },
        )
        resp = await auth_client.get(f"/employees/{emp_id}/leave")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    async def test_delete_leave_204(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "L5", "email": "l5@test.com"})
        emp_id = e.json()["id"]
        r = await auth_client.post(
            f"/employees/{emp_id}/leave",
            json={
                "from_date": "2026-10-01",
                "to_date": "2026-10-03",
                "leave_type": "emergency_leave",
            },
        )
        leave_id = r.json()["id"]
        resp = await auth_client.delete(f"/employees/{emp_id}/leave/{leave_id}")
        assert resp.status_code == 204

    async def test_delete_leave_404(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "L6", "email": "l6@test.com"})
        emp_id = e.json()["id"]
        resp = await auth_client.delete(f"/employees/{emp_id}/leave/nonexistent")
        assert resp.status_code == 404


class TestAdminLeaveList:
    async def test_admin_leave_list_overlap(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "AL1", "email": "al1@test.com"})
        emp_id = e.json()["id"]
        await auth_client.post(
            f"/employees/{emp_id}/leave",
            json={
                "from_date": "2026-07-28",
                "to_date": "2026-08-05",
                "leave_type": "annual_leave",
            },
        )
        resp = await auth_client.get("/leave", params={"from": "2026-08-01", "to": "2026-08-31"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1

    async def test_admin_leave_list_by_employee(self, auth_client: httpx.AsyncClient):
        e = await auth_client.post("/employees", json={"name": "AL2", "email": "al2@test.com"})
        emp_id = e.json()["id"]
        await auth_client.post(
            f"/employees/{emp_id}/leave",
            json={
                "from_date": "2026-11-01",
                "to_date": "2026-11-10",
                "leave_type": "maternity_leave",
            },
        )
        resp = await auth_client.get(
            "/leave",
            params={
                "from": "2026-01-01",
                "to": "2026-12-31",
                "employee_id": emp_id,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["employee_id"] == emp_id


class TestCalendarOutletFilter:
    async def test_calendar_with_outlet_id_returns_closure_blocks(
        self, auth_client: httpx.AsyncClient
    ):
        r = await auth_client.post("/outlets", json={"name": "CalOut"})
        outlet_id = r.json()["id"]

        e = await auth_client.post("/employees", json={"name": "CE", "email": "ce@test.com"})
        emp_id = e.json()["id"]
        await auth_client.post(f"/outlets/{outlet_id}/employees/{emp_id}")

        await auth_client.post(
            f"/outlets/{outlet_id}/closures",
            json={
                "from_datetime": "2026-06-15T00:00:00Z",
                "to_datetime": "2026-06-15T23:59:00Z",
                "name": "Holiday",
                "closure_type": "public_holiday",
            },
        )

        resp = await auth_client.get(
            "/availability/calendar",
            params={
                "from": "2026-06-15",
                "to": "2026-06-15",
                "employee_id": emp_id,
                "outlet_id": outlet_id,
            },
        )
        assert resp.status_code == 200
        blocks = resp.json()
        closure_blocks = [b for b in blocks if b["type"] == "closure"]
        assert len(closure_blocks) >= 1
        for b in closure_blocks:
            assert b["is_day_off"] is True
            assert b["closure_id"] is not None

    async def test_calendar_without_outlet_id_no_change(self, auth_client: httpx.AsyncClient):
        r = await auth_client.post("/outlets", json={"name": "CalOut2"})
        outlet_id = r.json()["id"]

        await auth_client.post(
            f"/outlets/{outlet_id}/closures",
            json={
                "from_date": "2026-06-15",
                "to_date": "2026-06-15",
                "name": "Holiday2",
                "closure_type": "public_holiday",
            },
        )

        resp = await auth_client.get(
            "/availability/calendar",
            params={"from": "2026-06-15", "to": "2026-06-15"},
        )
        assert resp.status_code == 200
        blocks = resp.json()
        closure_blocks = [b for b in blocks if b["type"] == "closure"]
        assert len(closure_blocks) == 0
