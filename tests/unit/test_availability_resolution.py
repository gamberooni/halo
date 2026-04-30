from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest

from booking_agent.domain.availability.models import (
    AvailabilityOverride,
    EmployeeSchedule,
    AvailabilityRule,
)
from booking_agent.domain.availability.service import AvailabilityService

TZ = timezone(timedelta(hours=0))


def _dt(day: int = 1, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(2026, 6, day, hour, minute, tzinfo=TZ)


class TestCheckSlotsResolution:
    """Unit tests for three-level resolution logic using mocked DAOs."""

    @pytest.fixture
    def svc(self) -> AvailabilityService:
        svc = AvailabilityService(session=AsyncMock())
        svc._rule_dao = AsyncMock()
        svc._schedule_dao = AsyncMock()
        svc._override_dao = AsyncMock()
        svc._closure_dao = AsyncMock()
        svc._leave_dao = AsyncMock()
        svc._appt_dao = AsyncMock()
        svc._appt_dao.list_confirmed_in_range = AsyncMock(return_value=[])
        svc._leave_dao.is_on_leave = AsyncMock(return_value=False)
        return svc

    async def test_day_off_override_returns_empty(self, svc: AvailabilityService):
        svc._override_dao.get_for_date = AsyncMock(
            return_value=AvailabilityOverride.new(
                employee_id="emp-1", date=date(2026, 6, 3), is_day_off=True
            )
        )
        result = await svc.check_slots(_dt(day=3), employee_id="emp-1")
        assert result == []

    async def test_partial_override_uses_override_window(self, svc: AvailabilityService):
        svc._override_dao.get_for_date = AsyncMock(
            return_value=AvailabilityOverride.new(
                employee_id="emp-1",
                date=date(2026, 6, 4),
                is_day_off=False,
                start_time="13:00",
                end_time="17:00",
            )
        )
        result = await svc.check_slots(_dt(day=4), employee_id="emp-1")
        assert len(result) == 1
        assert result[0].start.hour == 13
        assert result[0].end.hour == 17

    async def test_schedule_supersedes_rule(self, svc: AvailabilityService):
        svc._override_dao.get_for_date = AsyncMock(return_value=None)
        svc._schedule_dao.list_by_range = AsyncMock(
            return_value=[
                EmployeeSchedule.new(
                    employee_id="emp-1",
                    date=date(2026, 6, 5),
                    start_time="10:00",
                    end_time="14:00",
                )
            ]
        )
        result = await svc.check_slots(_dt(day=5), employee_id="emp-1")
        assert len(result) == 1
        assert result[0].start.hour == 10
        assert result[0].end.hour == 14
        svc._rule_dao.get_employee_rules.assert_not_called()

    async def test_rule_used_as_fallback(self, svc: AvailabilityService):
        svc._override_dao.get_for_date = AsyncMock(return_value=None)
        svc._schedule_dao.list_by_range = AsyncMock(return_value=[])
        svc._rule_dao.get_employee_rules = AsyncMock(
            return_value=[
                AvailabilityRule.new(
                    day_of_week=5,  # 2026-06-06 is Saturday
                    start_time="09:00",
                    end_time="18:00",
                    employee_id="emp-1",
                )
            ]
        )
        result = await svc.check_slots(_dt(day=6), employee_id="emp-1")
        assert len(result) == 1
        assert result[0].start.hour == 9

    async def test_no_employee_id_skips_override_and_schedule(self, svc: AvailabilityService):
        result = await svc.check_slots(_dt(day=6), employee_id=None)
        svc._override_dao.get_for_date.assert_not_called()
        svc._schedule_dao.list_by_range.assert_not_called()
        assert isinstance(result, list)
