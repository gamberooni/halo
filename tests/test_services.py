from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from booking_agent.domain.appointments.models import (
    Appointment,
    AppointmentStatus,
    ConflictError,
)
from booking_agent.domain.appointments.service import AppointmentService
from booking_agent.domain.availability.service import AvailabilityService
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.models import Employee

TZ = timezone(timedelta(hours=-4))


def _dt(hour: int, minute: int = 0, day: int = 28) -> datetime:
    return datetime(2026, 4, day, hour, minute, tzinfo=TZ)


class TestConflictDetection:
    async def test_no_conflict_created(self, booking_svc: AppointmentService):
        result = await booking_svc.create("Dentist", _dt(14), _dt(15))
        assert isinstance(result, Appointment)
        assert result.title == "Dentist"
        assert result.status == AppointmentStatus.CONFIRMED

    async def test_overlapping_conflict(self, booking_svc: AppointmentService):
        await booking_svc.create("Existing", _dt(14), _dt(15))
        result = await booking_svc.create("New", _dt(14, 30), _dt(15, 30))
        assert isinstance(result, ConflictError)
        assert "Existing" in result.message

    async def test_adjacent_no_conflict(self, booking_svc: AppointmentService):
        await booking_svc.create("First", _dt(14), _dt(15))
        result = await booking_svc.create("Second", _dt(15), _dt(16))
        assert isinstance(result, Appointment)
        assert result.title == "Second"

    async def test_cancelled_does_not_conflict(
        self, booking_svc: AppointmentService, appt_dao
    ):
        appt = Appointment.new("Cancelled", _dt(14), _dt(15))
        appt.status = AppointmentStatus.CANCELLED
        await appt_dao.create(appt)
        result = await booking_svc.create("New", _dt(14), _dt(15))
        assert isinstance(result, Appointment)


class TestCancelAppointment:
    async def test_cancel_success(self, booking_svc: AppointmentService):
        created = await booking_svc.create("Meeting", _dt(10), _dt(11))
        assert isinstance(created, Appointment)
        result = await booking_svc.cancel(created.id)
        assert result.status == AppointmentStatus.CANCELLED

    async def test_cancel_not_found(self, booking_svc: AppointmentService):
        with pytest.raises(ValueError, match="not found"):
            await booking_svc.cancel("nonexistent")

    async def test_cancel_already_cancelled(self, booking_svc: AppointmentService):
        created = await booking_svc.create("Meeting", _dt(10), _dt(11))
        assert isinstance(created, Appointment)
        await booking_svc.cancel(created.id)
        with pytest.raises(ValueError, match="already cancelled"):
            await booking_svc.cancel(created.id)


class TestDryRun:
    async def test_dry_run_create_no_persist(
        self, booking_svc: AppointmentService, appt_dao
    ):
        result = await booking_svc.create("Standup", _dt(10), _dt(10, 30), dry_run=True)
        assert isinstance(result, Appointment)
        assert result.title == "Standup"
        assert await appt_dao.list_confirmed_in_range(_dt(0), _dt(23, 59)) == []

    async def test_dry_run_cancel_no_persist(
        self, booking_svc: AppointmentService, appt_dao
    ):
        created = await booking_svc.create("Meeting", _dt(10), _dt(11))
        assert isinstance(created, Appointment)
        result = await booking_svc.cancel(created.id, dry_run=True)
        assert result.status == AppointmentStatus.CONFIRMED
        retrieved = await appt_dao.get_by_id(created.id)
        assert retrieved is not None
        assert retrieved.status == AppointmentStatus.CONFIRMED

    async def test_dry_run_still_checks_conflicts(
        self, booking_svc: AppointmentService
    ):
        await booking_svc.create("Existing", _dt(14), _dt(15))
        result = await booking_svc.create("New", _dt(14, 30), _dt(15, 30), dry_run=True)
        assert isinstance(result, ConflictError)


class TestCheckAvailability:
    async def test_no_rules_returns_empty(self, avail_svc: AvailabilityService):
        slots = await avail_svc.check_slots(_dt(9))
        assert slots == []

    async def test_full_day_available(self, avail_svc: AvailabilityService):
        await avail_svc.add_rule(1, "09:00", "17:00")
        slots = await avail_svc.check_slots(_dt(0, day=28))
        assert len(slots) == 1
        assert slots[0].start.astimezone(TZ).hour == 9
        assert slots[0].end.astimezone(TZ).hour == 17

    async def test_availability_with_booking(
        self, avail_svc: AvailabilityService, booking_svc: AppointmentService
    ):
        await avail_svc.add_rule(1, "09:00", "17:00")
        await booking_svc.create("Meeting", _dt(14, day=28), _dt(15, day=28))
        slots = await avail_svc.check_slots(_dt(0, day=28))
        assert len(slots) == 2
        assert slots[0].start.astimezone(TZ).hour == 9
        assert slots[0].end.astimezone(TZ).hour == 14
        assert slots[1].start.astimezone(TZ).hour == 15
        assert slots[1].end.astimezone(TZ).hour == 17

    async def test_multiple_rules_with_gap(self, avail_svc: AvailabilityService):
        await avail_svc.add_rule(1, "09:00", "12:00")
        await avail_svc.add_rule(1, "13:00", "17:00")
        slots = await avail_svc.check_slots(_dt(0, day=28))
        assert len(slots) == 2
        assert slots[0].start.astimezone(TZ).hour == 9
        assert slots[0].end.astimezone(TZ).hour == 12
        assert slots[1].start.astimezone(TZ).hour == 13
        assert slots[1].end.astimezone(TZ).hour == 17

    async def test_employee_no_rules_no_fallback(
        self, avail_svc: AvailabilityService, employee_dao: EmployeeDAO
    ):
        emp = Employee.new(name="NoSchedule", email="noschedule@example.com")
        await employee_dao.create(emp)
        await avail_svc.add_rule(1, "09:00", "17:00")
        slots = await avail_svc.check_slots(_dt(0, day=28), employee_id=emp.id)
        assert slots == []
