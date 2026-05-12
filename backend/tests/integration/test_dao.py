from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from halo.domain.appointments.models import Appointment, AppointmentStatus
from halo.domain.availability.models import AvailabilityRule
from halo.domain.appointments.dao import AppointmentDAO
from halo.domain.availability.dao import AvailabilityRuleDAO
from halo.exceptions import ConflictError

TZ = timezone(timedelta(hours=-4))


def _dt(hour: int, minute: int = 0, day_offset: int = 0) -> datetime:
    base = datetime(2026, 4, 28, hour, minute, tzinfo=TZ)
    return base + timedelta(days=day_offset)


class TestAppointmentDAO:
    async def test_create_and_retrieve(self, appt_dao: AppointmentDAO):
        appt = Appointment.new("Dentist", _dt(14), _dt(15))
        await appt_dao.create(appt)
        result = await appt_dao.get_by_id(appt.id)
        assert result is not None
        assert result.title == "Dentist"
        assert result.status == AppointmentStatus.CONFIRMED

    async def test_list_by_date_range(self, appt_dao: AppointmentDAO):
        a1 = Appointment.new("A", _dt(9), _dt(10))
        a2 = Appointment.new("B", _dt(14, day_offset=1), _dt(15, day_offset=1))
        a3 = Appointment.new("C", _dt(9, day_offset=5), _dt(10, day_offset=5))
        await appt_dao.create(a1)
        await appt_dao.create(a2)
        await appt_dao.create(a3)

        results = await appt_dao.list_by_date_range(_dt(0), _dt(23, 59, day_offset=1))
        assert len(results) == 2
        assert results[0].title == "A"
        assert results[1].title == "B"

    async def test_cancel_appointment(self, appt_dao: AppointmentDAO):
        appt = Appointment.new("Meeting", _dt(10), _dt(11))
        await appt_dao.create(appt)
        cancelled = await appt_dao.cancel(appt.id)
        assert cancelled.status == AppointmentStatus.CANCELLED

        retrieved = await appt_dao.get_by_id(appt.id)
        assert retrieved is not None
        assert retrieved.status == AppointmentStatus.CANCELLED

    async def test_cancel_already_cancelled(self, appt_dao: AppointmentDAO):
        appt = Appointment.new("Meeting", _dt(10), _dt(11))
        await appt_dao.create(appt)
        await appt_dao.cancel(appt.id)
        with pytest.raises(ConflictError, match="already cancelled"):
            await appt_dao.cancel(appt.id)

    async def test_list_confirmed_in_range(self, appt_dao: AppointmentDAO):
        confirmed = Appointment.new("Confirmed", _dt(14), _dt(15))
        cancelled = Appointment.new("Cancelled", _dt(16), _dt(17))
        cancelled.status = AppointmentStatus.CANCELLED
        await appt_dao.create(confirmed)
        await appt_dao.create(cancelled)

        results = await appt_dao.list_confirmed_in_range(_dt(0), _dt(23, 59))
        assert len(results) == 1
        assert results[0].title == "Confirmed"


class TestAvailabilityRuleDAO:
    async def test_create_and_list_all(self, rule_dao: AvailabilityRuleDAO):
        r1 = AvailabilityRule.new(0, "09:00", "17:00")
        r2 = AvailabilityRule.new(1, "09:00", "12:00")
        await rule_dao.create(r1)
        await rule_dao.create(r2)
        rules = await rule_dao.list_all()
        assert len(rules) == 2

    async def test_get_by_day_of_week(self, rule_dao: AvailabilityRuleDAO):
        r1 = AvailabilityRule.new(0, "09:00", "12:00")
        r2 = AvailabilityRule.new(0, "13:00", "17:00")
        r3 = AvailabilityRule.new(1, "09:00", "17:00")
        await rule_dao.create(r1)
        await rule_dao.create(r2)
        await rule_dao.create(r3)

        monday_rules = await rule_dao.get_by_day_of_week(0)
        assert len(monday_rules) == 2
        assert monday_rules[0].start_time == "09:00"
        assert monday_rules[1].start_time == "13:00"

    async def test_delete(self, rule_dao: AvailabilityRuleDAO):
        rule = AvailabilityRule.new(0, "09:00", "17:00")
        await rule_dao.create(rule)
        assert await rule_dao.delete(rule.id) is True
        assert await rule_dao.delete("nonexistent") is False
        assert len(await rule_dao.list_all()) == 0
