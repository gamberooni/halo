"""
Section 6 verification tests for the appointment-edit change.

Covers scenarios 6.1–6.15 from the tasks spec:
  6.1  PATCH with service_id change re-computes end_time from new service duration
  6.2  PATCH with start_time change shifts end_time by same delta
  6.3  Conflict check excludes the appointment being edited (no self-conflict)
  6.4  Conflict check returns 409 when new time/employee overlaps another appointment
  6.5  clear_employee=True triggers auto-assign and returns the assigned employee
  6.6  reminder_sent is reset to False when start_time changes
  6.7  Editing a cancelled appointment returns 404
  6.8  Dry-run mode returns preview without persisting
  6.9  Edit form pre-populates with current values  (API: GET /appointments returns all fields)
  6.10 Employee dropdown updates when service changes  (API: GET /bookings/available)
  6.11 Save calls PATCH /appointments/:id and refreshes the list
  6.12 Customer receives WhatsApp notification intent logged (no real send)
  6.13 Customer receives Messenger/Instagram notification intent logged (no real send)
  6.14 No notification sent for web-only customer
  6.15 Notification failure does not block the update
"""

from __future__ import annotations

import os

import logging
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import httpx

from booking_agent.domain.appointments.models import Appointment
from booking_agent.domain.availability.models import AvailabilityRule
from booking_agent.domain.chat.models import Conversation, Platform
from booking_agent.domain.customers.models import Customer
from booking_agent.domain.employees.models import Employee
from booking_agent.domain.services.models import Service
from booking_agent.infrastructure.database import Database

TEST_DSN = os.getenv(
    "TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"
)
TZ = timezone(timedelta(hours=-4))


def _dt(hour: int, minute: int = 0, day: int = 28) -> datetime:
    return datetime(2026, 4, day, hour, minute, tzinfo=TZ)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


# ---------------------------------------------------------------------------
# Helper: seed common fixtures directly against the DB (bypasses auth flow)
# ---------------------------------------------------------------------------


async def _seed(db: Database):
    """
    Create:
      - svc_short (30 min), svc_long (90 min)
      - emp (assigned to both services, with Mon-Fri 09-18 availability)
      - customer
    Returns (svc_short, svc_long, emp, customer) domain objects.
    """
    from booking_agent.domain.availability.dao import AvailabilityRuleDAO
    from booking_agent.domain.customers.dao import CustomerDAO
    from booking_agent.domain.employees.dao import EmployeeDAO
    from booking_agent.domain.services.dao import ServiceDAO

    async with db.session() as s:
        svc_dao = ServiceDAO(s)
        emp_dao = EmployeeDAO(s)
        cust_dao = CustomerDAO(s)
        rule_dao = AvailabilityRuleDAO(s)

        svc_short = Service.new("Short Cut", duration_minutes=30)
        svc_long = Service.new("Full Treatment", duration_minutes=90)
        await svc_dao.create(svc_short)
        await svc_dao.create(svc_long)

        emp = Employee.new("Alice", "alice@salon.com")
        await emp_dao.create(emp)
        await emp_dao.assign_service(emp.id, svc_short.id)
        await emp_dao.assign_service(emp.id, svc_long.id)

        # Mon–Fri availability
        for day in range(5):  # 0=Mon … 4=Fri
            rule = AvailabilityRule.new(day, "09:00", "18:00", employee_id=emp.id)
            await rule_dao.create(rule)

        cust = Customer.new("Bob Client", "bob@client.com")
        await cust_dao.create(cust)

    return svc_short, svc_long, emp, cust


async def _book(client: httpx.AsyncClient, **kwargs) -> dict:
    """POST /appointments and return the response body."""
    defaults = {
        "title": "Appointment",
        "start_time": _iso(_dt(10)),
        "end_time": _iso(_dt(11)),
    }
    defaults.update(kwargs)
    resp = await client.post("/appointments", json=defaults)
    assert resp.status_code == 201, resp.text
    return resp.json()


# ---------------------------------------------------------------------------
# 6.1 — PATCH with service_id change re-computes end_time
# ---------------------------------------------------------------------------


class TestServiceChangeRecomputesEndTime:
    async def test_patch_service_id_recomputes_end_time(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, svc_long, emp, _ = await _seed(db)
        await db.close()

        # Book a 30-min short cut: 10:00 – 10:30
        appt = await _book(
            auth_client,
            title="Short Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        # Patch to svc_long (90 min) — end_time should become 10:00 + 90 min = 11:30
        resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"service_id": svc_long.id},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        end = datetime.fromisoformat(body["end_time"])
        start = datetime.fromisoformat(body["start_time"])
        duration = (end - start).total_seconds() / 60
        assert duration == 90, f"Expected 90-min duration, got {duration}"
        assert body["service_id"] == svc_long.id


# ---------------------------------------------------------------------------
# 6.2 — PATCH with start_time change shifts end_time by same delta
# ---------------------------------------------------------------------------


class TestStartTimeShiftPreservesDuration:
    async def test_patch_start_time_shifts_end_time(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        # 10:00 – 10:30 (30 min)
        appt = await _book(
            auth_client,
            title="Short Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        # Move start to 11:00 — end should become 11:30
        resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"start_time": _iso(_dt(11))},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        end = datetime.fromisoformat(body["end_time"])
        start = datetime.fromisoformat(body["start_time"])
        duration = (end - start).total_seconds() / 60
        assert duration == 30, f"Expected 30-min duration, got {duration}"
        assert start.astimezone(TZ).hour == 11
        assert end.astimezone(TZ).hour == 11
        assert end.astimezone(TZ).minute == 30


# ---------------------------------------------------------------------------
# 6.3 — Self-conflict excluded (editing own time slot doesn't 409)
# ---------------------------------------------------------------------------


class TestSelfConflictExcluded:
    async def test_patch_same_time_no_conflict(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        # Patch only the title — time unchanged, same employee
        resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"title": "Renamed Cut"},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["title"] == "Renamed Cut"

    async def test_patch_overlapping_own_time_no_conflict(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        # 10:00 – 10:30
        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        # Shift by 10 minutes: 10:10 – 10:40 — still overlaps with original slot
        # but that IS this appointment, so no conflict
        resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"start_time": _iso(_dt(10, 10))},
        )
        assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# 6.4 — Real conflict returns 409
# ---------------------------------------------------------------------------


class TestRealConflictReturns409:
    async def test_patch_to_conflicting_time_returns_409(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        # Two appointments, same employee, different times
        await _book(
            auth_client,
            title="Blocker",
            start_time=_iso(_dt(14)),
            end_time=_iso(_dt(14, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )
        appt2 = await _book(
            auth_client,
            title="To Edit",
            start_time=_iso(_dt(12)),
            end_time=_iso(_dt(12, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        # Move appt2 into blocker's slot
        resp = await auth_client.patch(
            f"/appointments/{appt2['id']}",
            json={"start_time": _iso(_dt(14, 15))},
        )
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["code"] == "CONFLICT"


# ---------------------------------------------------------------------------
# 6.5 — clear_employee triggers auto-assign
# ---------------------------------------------------------------------------


class TestClearEmployeeAutoAssign:
    async def test_clear_employee_assigns_available_employee(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"clear_employee": True, "service_id": svc_short.id},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        # emp is the only capable employee and is available
        assert body["employee_id"] == emp.id

    async def test_clear_employee_no_available_returns_409(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        # Fill emp's slot at 10:00
        await _book(
            auth_client,
            title="Blocker",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )
        # Create second appointment at 10:00 with emp; now try clear_employee
        # Use a different employee to park this one — just create at another time
        appt2 = await _book(
            auth_client,
            title="To Clear",
            start_time=_iso(_dt(15)),
            end_time=_iso(_dt(15, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )
        # Move it to 10:00 with clear_employee — emp is busy, no one else available
        resp = await auth_client.patch(
            f"/appointments/{appt2['id']}",
            json={
                "start_time": _iso(_dt(10)),
                "clear_employee": True,
                "service_id": svc_short.id,
            },
        )
        assert resp.status_code == 409, resp.text


# ---------------------------------------------------------------------------
# 6.6 — reminder_sent reset when start_time changes
# ---------------------------------------------------------------------------


class TestReminderSentReset:
    async def test_start_time_change_resets_reminder_sent(self, auth_client: httpx.AsyncClient):
        from booking_agent.infrastructure.database import Database
        from booking_agent.domain.appointments.dao import AppointmentDAO

        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)

        # Create via DAO directly and set reminder_sent=True
        async with db.session() as s:
            dao = AppointmentDAO(s)
            appt_domain = Appointment.new(
                "Cut",
                _dt(10),
                _dt(10, 30),
                employee_id=emp.id,
                service_id=svc_short.id,
            )
            await dao.create(appt_domain)
            appt_domain.reminder_sent = True
            await dao.update(appt_domain)

        appt_id = appt_domain.id
        await db.close()

        # Confirm reminder_sent is True in DB before patch
        db2 = Database(TEST_DSN)
        db2.connect()
        async with db2.session() as s:
            fetched = await AppointmentDAO(s).get_by_id(appt_id)
            assert fetched is not None and fetched.reminder_sent is True
        await db2.close()

        # Now PATCH start_time
        resp = await auth_client.patch(
            f"/appointments/{appt_id}",
            json={"start_time": _iso(_dt(11))},
        )
        assert resp.status_code == 200, resp.text

        # Verify reminder_sent is False in DB
        db3 = Database(TEST_DSN)
        db3.connect()
        async with db3.session() as s:
            updated = await AppointmentDAO(s).get_by_id(appt_id)
            assert updated is not None
            assert updated.reminder_sent is False, "reminder_sent should be reset to False"
        await db3.close()

    async def test_title_only_change_does_not_reset_reminder_sent(
        self, auth_client: httpx.AsyncClient
    ):
        from booking_agent.domain.appointments.dao import AppointmentDAO

        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)

        async with db.session() as s:
            dao = AppointmentDAO(s)
            appt_domain = Appointment.new(
                "Cut",
                _dt(10),
                _dt(10, 30),
                employee_id=emp.id,
                service_id=svc_short.id,
            )
            await dao.create(appt_domain)
            appt_domain.reminder_sent = True
            await dao.update(appt_domain)

        appt_id = appt_domain.id
        await db.close()

        # Only title changes — reminder_sent should remain True
        resp = await auth_client.patch(
            f"/appointments/{appt_id}",
            json={"title": "New Title"},
        )
        assert resp.status_code == 200, resp.text

        db2 = Database(TEST_DSN)
        db2.connect()
        async with db2.session() as s:
            updated = await AppointmentDAO(s).get_by_id(appt_id)
            assert updated is not None
            assert updated.reminder_sent is True, "reminder_sent should remain True"
        await db2.close()


# ---------------------------------------------------------------------------
# 6.7 — Editing a cancelled appointment returns 404
# ---------------------------------------------------------------------------


class TestEditCancelledAppointmentReturns404:
    async def test_patch_cancelled_returns_404(self, auth_client: httpx.AsyncClient):
        appt = await _book(
            auth_client,
            title="To Cancel",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(11)),
        )
        # Cancel it
        del_resp = await auth_client.delete(f"/appointments/{appt['id']}")
        assert del_resp.status_code == 200

        # Now try to edit
        resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"title": "Edited"},
        )
        assert resp.status_code == 404, resp.text
        assert resp.json()["detail"]["code"] == "NOT_FOUND"


# ---------------------------------------------------------------------------
# 6.8 — Dry-run returns preview without persisting
# ---------------------------------------------------------------------------


class TestDryRun:
    async def test_patch_dry_run_no_persist(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        appt = await _book(
            auth_client,
            title="Original",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        resp = await auth_client.patch(
            f"/appointments/{appt['id']}?dry_run=true",
            json={"title": "Preview Title"},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["title"] == "Preview Title"

        # Verify title was NOT persisted
        list_resp = await auth_client.get(
            "/appointments",
            params={
                "start_date": _iso(_dt(0)),
                "end_date": _iso(_dt(23, 59)),
            },
        )
        titles = [a["title"] for a in list_resp.json()["appointments"]]
        assert "Preview Title" not in titles
        assert "Original" in titles


# ---------------------------------------------------------------------------
# 6.9 — GET /appointments returns all fields needed to pre-populate edit form
# ---------------------------------------------------------------------------


class TestGetReturnsAllFields:
    async def test_list_returns_all_enriched_fields(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, cust = await _seed(db)
        await db.close()

        await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
            customer_id=cust.id,
        )

        resp = await auth_client.get(
            "/appointments",
            params={
                "start_date": _iso(_dt(0)),
                "end_date": _iso(_dt(23, 59)),
            },
        )
        assert resp.status_code == 200
        appts = resp.json()["appointments"]
        assert len(appts) == 1
        a = appts[0]
        # All fields the frontend needs to pre-populate the edit form
        assert a["service_id"] == svc_short.id
        assert a["employee_id"] == emp.id
        assert a["employee_name"] == "Alice"
        assert a["service_name"] == "Short Cut"
        assert a["start_time"] is not None
        assert a["end_time"] is not None
        assert a["title"] == "Cut"


# ---------------------------------------------------------------------------
# 6.10 — GET /bookings/available returns employees filtered by service + date
# ---------------------------------------------------------------------------


class TestAvailableEndpointForEditForm:
    async def test_available_returns_capable_employees_for_service_date(
        self, auth_client: httpx.AsyncClient
    ):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, svc_long, emp, _ = await _seed(db)
        await db.close()

        # Monday 2026-04-27 at 10:00
        mon = datetime(2026, 4, 27, 10, 0, tzinfo=TZ)
        resp = await auth_client.get(
            "/bookings/available",
            params={"service_id": svc_short.id, "date": mon.isoformat()},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert len(data) >= 1
        emp_ids = [item["employee"]["id"] for item in data]
        assert emp.id in emp_ids

    async def test_available_excludes_employees_with_conflict(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, _ = await _seed(db)
        await db.close()

        # Monday 10:00 — book emp's entire morning
        mon = datetime(2026, 4, 27, 10, 0, tzinfo=TZ)
        await _book(
            auth_client,
            title="Blocker",
            start_time=mon.isoformat(),
            end_time=(mon + timedelta(hours=8)).isoformat(),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        # Now check availability — emp should have no slots at 10:00
        resp = await auth_client.get(
            "/bookings/available",
            params={"service_id": svc_short.id, "date": mon.isoformat()},
        )
        assert resp.status_code == 200
        # emp may still appear but should have no slot containing 10:00
        for item in resp.json():
            if item["employee"]["id"] == emp.id:
                slots = item["slots"]
                for slot in slots:
                    slot_start = datetime.fromisoformat(slot["start"])
                    slot_end = datetime.fromisoformat(slot["end"])
                    assert not (slot_start <= mon < slot_end), (
                        f"emp should have no slot at {mon}: {slot}"
                    )


# ---------------------------------------------------------------------------
# 6.11 — Save calls PATCH and refreshes list (integration: update is reflected)
# ---------------------------------------------------------------------------


class TestUpdateReflectedInList:
    async def test_patch_update_reflected_in_list(self, auth_client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, svc_long, emp, _ = await _seed(db)
        await db.close()

        appt = await _book(
            auth_client,
            title="Original Title",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
        )

        patch_resp = await auth_client.patch(
            f"/appointments/{appt['id']}",
            json={"title": "Updated Title", "service_id": svc_long.id},
        )
        assert patch_resp.status_code == 200

        list_resp = await auth_client.get(
            "/appointments",
            params={
                "start_date": _iso(_dt(0)),
                "end_date": _iso(_dt(23, 59)),
            },
        )
        appts = list_resp.json()["appointments"]
        assert len(appts) == 1
        updated = appts[0]
        assert updated["title"] == "Updated Title"
        assert updated["service_id"] == svc_long.id
        # end_time should reflect new 90-min duration
        end = datetime.fromisoformat(updated["end_time"])
        start = datetime.fromisoformat(updated["start_time"])
        assert (end - start).total_seconds() / 60 == 90


# ---------------------------------------------------------------------------
# 6.12 — WhatsApp notification intent logged (no real send)
# ---------------------------------------------------------------------------


class TestWhatsAppNotificationLogged:
    async def test_whatsapp_notification_logged_on_update(
        self, auth_client: httpx.AsyncClient, caplog
    ):
        from booking_agent.domain.chat.dao import ConversationDAO

        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, cust = await _seed(db)

        # Create a WhatsApp conversation for the customer
        async with db.session() as s:
            conv = Conversation.new(
                customer_id=cust.id,
                platform=Platform.WHATSAPP,
                platform_conversation_id="whatsapp-123",
            )
            await ConversationDAO(s).create(conv)
        await db.close()

        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
            customer_id=cust.id,
        )

        with caplog.at_level(logging.INFO, logger="booking_agent.api.routes.appointments"):
            resp = await auth_client.patch(
                f"/appointments/{appt['id']}",
                json={"title": "Updated Cut"},
            )

        assert resp.status_code == 200, resp.text
        # Background tasks run inline in test transport — check log
        assert any(
            "appointment_updated" in record.message or "WhatsApp" in record.message
            for record in caplog.records
        ), f"Expected WhatsApp notification log. Got: {[r.message for r in caplog.records]}"


# ---------------------------------------------------------------------------
# 6.13 — Messenger/Instagram notification intent logged
# ---------------------------------------------------------------------------


class TestInstagramNotificationLogged:
    async def test_instagram_notification_logged_on_update(
        self, auth_client: httpx.AsyncClient, caplog
    ):
        from booking_agent.domain.chat.dao import ConversationDAO

        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, cust = await _seed(db)

        async with db.session() as s:
            conv = Conversation.new(
                customer_id=cust.id,
                platform=Platform.INSTAGRAM,
                platform_conversation_id="ig-456",
            )
            await ConversationDAO(s).create(conv)
        await db.close()

        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
            customer_id=cust.id,
        )

        with caplog.at_level(logging.INFO, logger="booking_agent.api.routes.appointments"):
            resp = await auth_client.patch(
                f"/appointments/{appt['id']}",
                json={"title": "Updated Cut"},
            )

        assert resp.status_code == 200, resp.text
        assert any(
            "INSTAGRAM" in record.message or "instagram" in record.message.lower()
            for record in caplog.records
        ), f"Expected Instagram notification log. Got: {[r.message for r in caplog.records]}"


# ---------------------------------------------------------------------------
# 6.14 — No notification for web-only customer
# ---------------------------------------------------------------------------


class TestNoNotificationForWebCustomer:
    async def test_web_only_customer_no_notification_log(
        self, auth_client: httpx.AsyncClient, caplog
    ):
        from booking_agent.domain.chat.dao import ConversationDAO

        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, cust = await _seed(db)

        # Web conversation only
        async with db.session() as s:
            conv = Conversation.new(
                customer_id=cust.id,
                platform=Platform.WEB,
            )
            await ConversationDAO(s).create(conv)
        await db.close()

        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
            customer_id=cust.id,
        )

        with caplog.at_level(logging.INFO, logger="booking_agent.api.routes.appointments"):
            resp = await auth_client.patch(
                f"/appointments/{appt['id']}",
                json={"title": "Updated Cut"},
            )

        assert resp.status_code == 200, resp.text
        # No WhatsApp/Instagram/Messenger log lines
        notification_logs = [
            r.message
            for r in caplog.records
            if any(w in r.message for w in ("WhatsApp", "INSTAGRAM", "instagram", "Messenger"))
        ]
        assert notification_logs == [], f"Unexpected notification logs: {notification_logs}"

    async def test_no_conversations_no_notification(self, auth_client: httpx.AsyncClient, caplog):
        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, cust = await _seed(db)
        await db.close()

        # No conversations at all
        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
            customer_id=cust.id,
        )

        with caplog.at_level(logging.INFO, logger="booking_agent.api.routes.appointments"):
            resp = await auth_client.patch(
                f"/appointments/{appt['id']}",
                json={"title": "Updated Cut"},
            )

        assert resp.status_code == 200, resp.text
        notification_logs = [
            r.message
            for r in caplog.records
            if any(w in r.message for w in ("WhatsApp", "INSTAGRAM", "Messenger"))
        ]
        assert notification_logs == []


# ---------------------------------------------------------------------------
# 6.15 — Notification failure does not block the update
# ---------------------------------------------------------------------------


class TestNotificationFailureDoesNotBlockUpdate:
    async def test_update_succeeds_even_if_notification_raises(
        self, auth_client: httpx.AsyncClient
    ):
        from booking_agent.domain.chat.dao import ConversationDAO

        db = Database(TEST_DSN)
        db.connect()
        svc_short, _, emp, cust = await _seed(db)

        async with db.session() as s:
            conv = Conversation.new(
                customer_id=cust.id,
                platform=Platform.WHATSAPP,
                platform_conversation_id="wa-999",
            )
            await ConversationDAO(s).create(conv)
        await db.close()

        appt = await _book(
            auth_client,
            title="Cut",
            start_time=_iso(_dt(10)),
            end_time=_iso(_dt(10, 30)),
            employee_id=emp.id,
            service_id=svc_short.id,
            customer_id=cust.id,
        )

        # Patch the inner notification helper to raise — the outer wrapper must swallow it
        with patch(
            "booking_agent.api.routes.appointments._do_notify_customer_update",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Simulated notification failure"),
        ):
            resp = await auth_client.patch(
                f"/appointments/{appt['id']}",
                json={"title": "Should Still Update"},
            )

        # Update should succeed regardless
        assert resp.status_code == 200, resp.text
        assert resp.json()["title"] == "Should Still Update"

        # Verify it's persisted
        list_resp = await auth_client.get(
            "/appointments",
            params={
                "start_date": _iso(_dt(0)),
                "end_date": _iso(_dt(23, 59)),
            },
        )
        titles = [a["title"] for a in list_resp.json()["appointments"]]
        assert "Should Still Update" in titles
