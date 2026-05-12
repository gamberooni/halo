from __future__ import annotations

from datetime import datetime, UTC

import pytest
from unittest.mock import AsyncMock, MagicMock

from halo.domain.outlets.models import Outlet
from halo.domain.closures.models import BusinessClosure, ClosureType
from halo.domain.leaves.models import EmployeeLeave, LeaveType
from halo.domain.availability.service import AvailabilityService
from halo.exceptions import BadRequestError
from datetime import date


class TestOutletNew:
    def test_create_basic(self):
        outlet = Outlet.new(name="Main Street", address="1 Main St")
        assert outlet.name == "Main Street"
        assert outlet.address == "1 Main St"
        assert outlet.is_active is True
        assert outlet.id

    def test_empty_name_raises(self):
        with pytest.raises(BadRequestError, match="Outlet name must be non-empty"):
            Outlet.new(name="")

    def test_whitespace_name_raises(self):
        with pytest.raises(BadRequestError, match="Outlet name must be non-empty"):
            Outlet.new(name="   ")


class TestBusinessClosureNew:
    def test_public_holiday(self):
        closure = BusinessClosure.new(
            outlet_id="outlet-1",
            from_datetime=datetime(2026, 12, 25, 0, 0, tzinfo=UTC),
            to_datetime=datetime(2026, 12, 25, 23, 59, tzinfo=UTC),
            name="Christmas Day",
            closure_type=ClosureType.PUBLIC_HOLIDAY,
        )
        assert closure.outlet_id == "outlet-1"
        assert closure.from_datetime == datetime(2026, 12, 25, 0, 0, tzinfo=UTC)
        assert closure.to_datetime == datetime(2026, 12, 25, 23, 59, tzinfo=UTC)
        assert closure.name == "Christmas Day"
        assert closure.closure_type == ClosureType.PUBLIC_HOLIDAY
        assert closure.id

    def test_planned_closure(self):
        closure = BusinessClosure.new(
            outlet_id="outlet-1",
            from_datetime=datetime(2026, 3, 10, 0, 0, tzinfo=UTC),
            to_datetime=datetime(2026, 3, 10, 23, 59, tzinfo=UTC),
            name="Stock Take",
            closure_type=ClosureType.PLANNED_CLOSURE,
        )
        assert closure.closure_type == ClosureType.PLANNED_CLOSURE

    def test_with_notes(self):
        closure = BusinessClosure.new(
            outlet_id="outlet-1",
            from_datetime=datetime(2026, 6, 1, 0, 0, tzinfo=UTC),
            to_datetime=datetime(2026, 6, 3, 23, 59, tzinfo=UTC),
            name="Renovation",
            closure_type=ClosureType.PLANNED_CLOSURE,
            notes="Store renovation",
        )
        assert closure.notes == "Store renovation"


class TestEmployeeLeaveNew:
    def test_single_day_sick_leave(self):
        leave = EmployeeLeave.new(
            employee_id="emp-1",
            from_date=date(2026, 6, 5),
            to_date=date(2026, 6, 5),
            leave_type=LeaveType.SICK_LEAVE,
        )
        assert leave.employee_id == "emp-1"
        assert leave.from_date == date(2026, 6, 5)
        assert leave.to_date == date(2026, 6, 5)
        assert leave.leave_type == LeaveType.SICK_LEAVE
        assert leave.id

    def test_multi_day_annual_leave(self):
        leave = EmployeeLeave.new(
            employee_id="emp-1",
            from_date=date(2026, 8, 1),
            to_date=date(2026, 8, 14),
            leave_type=LeaveType.ANNUAL_LEAVE,
        )
        assert leave.from_date == date(2026, 8, 1)
        assert leave.to_date == date(2026, 8, 14)
        assert leave.leave_type == LeaveType.ANNUAL_LEAVE

    def test_to_date_before_from_date_raises(self):
        with pytest.raises(BadRequestError, match="to_date must be on or after from_date"):
            EmployeeLeave.new(
                employee_id="emp-1",
                from_date=date(2026, 6, 10),
                to_date=date(2026, 6, 9),
                leave_type=LeaveType.OTHER,
            )

    def test_all_leave_types(self):
        for lt in LeaveType:
            leave = EmployeeLeave.new(
                employee_id="emp-1",
                from_date=date(2026, 1, 1),
                to_date=date(2026, 1, 3),
                leave_type=lt,
            )
            assert leave.leave_type == lt


class TestCheckSlotsResolution:
    @pytest.mark.asyncio
    async def test_closure_blocks_all(self):
        svc = AvailabilityService(session=MagicMock())
        svc._closure_dao = AsyncMock()
        svc._leave_dao = AsyncMock()
        svc._override_dao = AsyncMock()
        svc._schedule_dao = AsyncMock()
        svc._rule_dao = AsyncMock()
        svc._appt_dao = AsyncMock()

        # Full-day closure covering 2026-12-25 00:00–23:59 UTC
        svc._closure_dao.get_for_datetime_range.return_value = [
            BusinessClosure(
                id="c-1",
                outlet_id="outlet-1",
                from_datetime=datetime(2026, 12, 25, 0, 0, tzinfo=UTC),
                to_datetime=datetime(2026, 12, 25, 23, 59, tzinfo=UTC),
                name="Christmas Day",
                closure_type=ClosureType.PUBLIC_HOLIDAY,
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
                updated_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        ]

        result = await svc.check_slots(
            date=datetime(2026, 12, 25, 10, 0),
            employee_id="emp-1",
            outlet_id="outlet-1",
        )
        assert result == []

        # Leave and override should not be checked
        svc._leave_dao.is_on_leave.assert_not_called()
        svc._override_dao.get_for_date.assert_not_called()

    @pytest.mark.asyncio
    async def test_leave_blocks_before_override(self):
        svc = AvailabilityService(session=MagicMock())
        svc._closure_dao = AsyncMock()
        svc._leave_dao = AsyncMock()
        svc._override_dao = AsyncMock()
        svc._schedule_dao = AsyncMock()
        svc._rule_dao = AsyncMock()
        svc._appt_dao = AsyncMock()

        svc._closure_dao.get_for_datetime_range.return_value = []
        svc._leave_dao.is_on_leave.return_value = True

        result = await svc.check_slots(
            date=datetime(2026, 8, 5, 10, 0),
            employee_id="emp-1",
            outlet_id="outlet-1",
        )
        assert result == []

        # Override should not be checked
        svc._override_dao.get_for_date.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_outlet_id_skips_closure_check(self):
        svc = AvailabilityService(session=MagicMock())
        svc._closure_dao = AsyncMock()
        svc._leave_dao = AsyncMock()
        svc._override_dao = AsyncMock()
        svc._schedule_dao = AsyncMock()
        svc._rule_dao = AsyncMock()
        svc._appt_dao = AsyncMock()

        svc._leave_dao.is_on_leave.return_value = False
        svc._override_dao.get_for_date.return_value = None
        svc._schedule_dao.list_by_range.return_value = []
        svc._rule_dao.get_employee_rules.return_value = []

        result = await svc.check_slots(
            date=datetime(2026, 12, 25, 10, 0),
            employee_id="emp-1",
        )
        assert result == []

        # Closure should NOT be checked when outlet_id is None
        svc._closure_dao.get_for_datetime_range.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_employee_id_skips_leave_check(self):
        svc = AvailabilityService(session=MagicMock())
        svc._closure_dao = AsyncMock()
        svc._leave_dao = AsyncMock()
        svc._override_dao = AsyncMock()
        svc._schedule_dao = AsyncMock()
        svc._rule_dao = AsyncMock()
        svc._appt_dao = AsyncMock()

        svc._closure_dao.get_for_datetime_range.return_value = []
        svc._rule_dao.get_global_rules.return_value = []

        result = await svc.check_slots(
            date=datetime(2026, 8, 5, 10, 0),
            outlet_id="outlet-1",
        )
        assert result == []

        # Leave should NOT be checked when employee_id is None
        svc._leave_dao.is_on_leave.assert_not_called()
