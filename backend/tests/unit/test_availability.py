from __future__ import annotations

from datetime import date

import pytest

from halo.domain.availability.models import EmployeeSchedule, AvailabilityOverride
from halo.exceptions import BadRequestError


class TestEmployeeScheduleNew:
    def test_create_basic(self):
        s = EmployeeSchedule.new(
            employee_id="emp-1",
            date=date(2026, 6, 1),
            start_time="09:00",
            end_time="17:00",
        )
        assert s.employee_id == "emp-1"
        assert s.date == date(2026, 6, 1)
        assert s.start_time == "09:00"
        assert s.end_time == "17:00"
        assert s.service_ids == []
        assert s.notes is None

    def test_create_with_services_and_notes(self):
        s = EmployeeSchedule.new(
            employee_id="emp-1",
            date=date(2026, 6, 1),
            start_time="10:00",
            end_time="14:00",
            service_ids=["svc-a", "svc-b"],
            notes="morning shift",
        )
        assert s.service_ids == ["svc-a", "svc-b"]
        assert s.notes == "morning shift"

    def test_end_not_after_start_raises(self):
        with pytest.raises(BadRequestError, match="end_time must be after start_time"):
            EmployeeSchedule.new(
                employee_id="emp-1",
                date=date(2026, 6, 1),
                start_time="17:00",
                end_time="09:00",
            )

    def test_end_equals_start_raises(self):
        with pytest.raises(BadRequestError, match="end_time must be after start_time"):
            EmployeeSchedule.new(
                employee_id="emp-1",
                date=date(2026, 6, 1),
                start_time="09:00",
                end_time="09:00",
            )


class TestAvailabilityOverrideNew:
    def test_create_day_off(self):
        o = AvailabilityOverride.new(
            employee_id="emp-1",
            date=date(2026, 6, 3),
            is_day_off=True,
        )
        assert o.employee_id == "emp-1"
        assert o.date == date(2026, 6, 3)
        assert o.is_day_off is True
        assert o.start_time is None
        assert o.end_time is None

    def test_create_partial_window(self):
        o = AvailabilityOverride.new(
            employee_id="emp-1",
            date=date(2026, 6, 4),
            is_day_off=False,
            start_time="13:00",
            end_time="17:00",
        )
        assert o.is_day_off is False
        assert o.start_time == "13:00"
        assert o.end_time == "17:00"

    def test_partial_without_times_raises(self):
        with pytest.raises(BadRequestError, match="start_time and end_time are required"):
            AvailabilityOverride.new(
                employee_id="emp-1",
                date=date(2026, 6, 4),
                is_day_off=False,
            )

    def test_partial_with_only_start_raises(self):
        with pytest.raises(BadRequestError, match="start_time and end_time are required"):
            AvailabilityOverride.new(
                employee_id="emp-1",
                date=date(2026, 6, 4),
                is_day_off=False,
                start_time="09:00",
            )

    def test_partial_end_not_after_start_raises(self):
        with pytest.raises(BadRequestError, match="end_time must be after start_time"):
            AvailabilityOverride.new(
                employee_id="emp-1",
                date=date(2026, 6, 4),
                is_day_off=False,
                start_time="17:00",
                end_time="09:00",
            )
