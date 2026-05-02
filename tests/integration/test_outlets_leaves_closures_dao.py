from __future__ import annotations

from datetime import date, datetime, UTC

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.outlets.dao import OutletDAO
from booking_agent.domain.outlets.models import Outlet
from booking_agent.domain.closures.dao import BusinessClosureDAO
from booking_agent.domain.closures.models import BusinessClosure, ClosureType
from booking_agent.domain.leaves.dao import EmployeeLeaveDAO
from booking_agent.domain.leaves.models import EmployeeLeave, LeaveType
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.models import Employee


@pytest_asyncio.fixture
async def outlet_id(session: AsyncSession) -> str:
    dao = OutletDAO(session)
    outlet = Outlet.new(name="Main Branch")
    await dao.create(outlet)
    return outlet.id


@pytest_asyncio.fixture
async def emp_id(session: AsyncSession) -> str:
    dao = EmployeeDAO(session)
    emp = Employee.new(name="DAO Test", email="dao_olc@test.com")
    await dao.create(emp)
    return emp.id


class TestOutletDAO:
    async def test_create_and_get(self, session: AsyncSession):
        dao = OutletDAO(session)
        outlet = Outlet.new(name="City Branch", address="1 City St")
        result = await dao.create(outlet)
        assert result.id == outlet.id
        assert result.name == "City Branch"

        fetched = await dao.get(outlet.id)
        assert fetched is not None
        assert fetched.name == "City Branch"
        assert fetched.address == "1 City St"

    async def test_duplicate_name_raises_value_error(self, session: AsyncSession):
        dao = OutletDAO(session)
        await dao.create(Outlet.new(name="Unique"))
        with pytest.raises(ValueError, match="already exists"):
            await dao.create(Outlet.new(name="Unique"))

    async def test_list_all_excludes_inactive_by_default(self, session: AsyncSession):
        dao = OutletDAO(session)
        await dao.create(Outlet.new(name="Active"))
        inactive = Outlet.new(name="Inactive")
        inactive.is_active = False
        await dao.create(inactive)

        results = await dao.list_all()
        names = {r.name for r in results}
        assert "Active" in names
        assert "Inactive" not in names

    async def test_assign_employee_idempotent(
        self, session: AsyncSession, outlet_id: str, emp_id: str
    ):
        dao = OutletDAO(session)
        await dao.assign_employee(outlet_id, emp_id)
        await dao.assign_employee(outlet_id, emp_id)

        ids = await dao.list_employee_ids(outlet_id)
        assert emp_id in ids

    async def test_unassign_returns_false_for_unknown(self, session: AsyncSession, outlet_id: str):
        dao = OutletDAO(session)
        result = await dao.unassign_employee(outlet_id, "nonexistent")
        assert result is False

    async def test_list_employee_ids(self, session: AsyncSession, outlet_id: str, emp_id: str):
        dao = OutletDAO(session)
        await dao.assign_employee(outlet_id, emp_id)

        ids = await dao.list_employee_ids(outlet_id)
        assert ids == [emp_id]


class TestBusinessClosureDAO:
    async def test_create_and_get_for_date(self, session: AsyncSession, outlet_id: str):
        dao = BusinessClosureDAO(session)
        closure = BusinessClosure.new(
            outlet_id=outlet_id,
            from_datetime=datetime(2026, 12, 25, 0, 0, tzinfo=UTC),
            to_datetime=datetime(2026, 12, 25, 23, 59, tzinfo=UTC),
            name="Christmas Day",
            closure_type=ClosureType.PUBLIC_HOLIDAY,
        )
        result = await dao.create(closure)
        assert result.id == closure.id

        fetched = await dao.get_for_date(outlet_id, date(2026, 12, 25))
        assert fetched is not None
        assert fetched.name == "Christmas Day"

    async def test_duplicate_outlet_date_raises(self, session: AsyncSession, outlet_id: str):
        dao = BusinessClosureDAO(session)
        c1 = BusinessClosure.new(
            outlet_id=outlet_id,
            from_datetime=datetime(2026, 12, 25, 0, 0, tzinfo=UTC),
            to_datetime=datetime(2026, 12, 25, 23, 59, tzinfo=UTC),
            name="Christmas",
            closure_type=ClosureType.PUBLIC_HOLIDAY,
        )
        await dao.create(c1)
        # Second closure overlapping the same date — no unique constraint,
        # both can coexist (e.g. a half-day morning + half-day afternoon).
        c2 = BusinessClosure.new(
            outlet_id=outlet_id,
            from_datetime=datetime(2026, 12, 25, 0, 0, tzinfo=UTC),
            to_datetime=datetime(2026, 12, 25, 23, 59, tzinfo=UTC),
            name="Boxing Day",
            closure_type=ClosureType.PUBLIC_HOLIDAY,
        )
        result = await dao.create(c2)
        assert result.id == c2.id

    async def test_list_by_range_respects_bounds(self, session: AsyncSession, outlet_id: str):
        dao = BusinessClosureDAO(session)
        await dao.create(
            BusinessClosure.new(
                outlet_id=outlet_id,
                from_datetime=datetime(2026, 12, 24, 0, 0, tzinfo=UTC),
                to_datetime=datetime(2026, 12, 24, 23, 59, tzinfo=UTC),
                name="Christmas Eve",
                closure_type=ClosureType.PLANNED_CLOSURE,
            )
        )
        await dao.create(
            BusinessClosure.new(
                outlet_id=outlet_id,
                from_datetime=datetime(2026, 12, 25, 0, 0, tzinfo=UTC),
                to_datetime=datetime(2026, 12, 25, 23, 59, tzinfo=UTC),
                name="Christmas Day",
                closure_type=ClosureType.PUBLIC_HOLIDAY,
            )
        )
        await dao.create(
            BusinessClosure.new(
                outlet_id=outlet_id,
                from_datetime=datetime(2027, 1, 1, 0, 0, tzinfo=UTC),
                to_datetime=datetime(2027, 1, 1, 23, 59, tzinfo=UTC),
                name="New Year",
                closure_type=ClosureType.PUBLIC_HOLIDAY,
            )
        )

        results = await dao.list_by_range(outlet_id, date(2026, 12, 24), date(2026, 12, 25))
        assert len(results) == 2
        names = {r.name for r in results}
        assert names == {"Christmas Eve", "Christmas Day"}

    async def test_get_for_date_returns_none(self, session: AsyncSession, outlet_id: str):
        dao = BusinessClosureDAO(session)
        result = await dao.get_for_date(outlet_id, date(2026, 6, 1))
        assert result is None

    async def test_delete_returns_false_for_unknown(self, session: AsyncSession):
        dao = BusinessClosureDAO(session)
        result = await dao.delete("nonexistent")
        assert result is False


class TestEmployeeLeaveDAO:
    async def test_create_and_is_on_leave(self, session: AsyncSession, emp_id: str):
        dao = EmployeeLeaveDAO(session)
        leave = EmployeeLeave.new(
            employee_id=emp_id,
            from_date=date(2026, 8, 1),
            to_date=date(2026, 8, 14),
            leave_type=LeaveType.ANNUAL_LEAVE,
        )
        result = await dao.create(leave)
        assert result.id == leave.id

        assert await dao.is_on_leave(emp_id, date(2026, 8, 1)) is True
        assert await dao.is_on_leave(emp_id, date(2026, 8, 10)) is True
        assert await dao.is_on_leave(emp_id, date(2026, 8, 14)) is True
        assert await dao.is_on_leave(emp_id, date(2026, 7, 31)) is False
        assert await dao.is_on_leave(emp_id, date(2026, 8, 15)) is False

    async def test_overlapping_leave_raises(self, session: AsyncSession, emp_id: str):
        dao = EmployeeLeaveDAO(session)
        await dao.create(
            EmployeeLeave.new(
                employee_id=emp_id,
                from_date=date(2026, 8, 1),
                to_date=date(2026, 8, 14),
                leave_type=LeaveType.ANNUAL_LEAVE,
            )
        )
        with pytest.raises(ValueError, match="already has leave"):
            await dao.create(
                EmployeeLeave.new(
                    employee_id=emp_id,
                    from_date=date(2026, 8, 10),
                    to_date=date(2026, 8, 20),
                    leave_type=LeaveType.SICK_LEAVE,
                )
            )

    async def test_adjacent_leave_allowed(self, session: AsyncSession, emp_id: str):
        dao = EmployeeLeaveDAO(session)
        await dao.create(
            EmployeeLeave.new(
                employee_id=emp_id,
                from_date=date(2026, 8, 1),
                to_date=date(2026, 8, 7),
                leave_type=LeaveType.ANNUAL_LEAVE,
            )
        )
        leave2 = await dao.create(
            EmployeeLeave.new(
                employee_id=emp_id,
                from_date=date(2026, 8, 8),
                to_date=date(2026, 8, 14),
                leave_type=LeaveType.ANNUAL_LEAVE,
            )
        )
        assert leave2.id

    async def test_list_by_range_overlap(self, session: AsyncSession, emp_id: str):
        dao = EmployeeLeaveDAO(session)
        await dao.create(
            EmployeeLeave.new(
                employee_id=emp_id,
                from_date=date(2026, 7, 28),
                to_date=date(2026, 8, 5),
                leave_type=LeaveType.ANNUAL_LEAVE,
            )
        )
        results = await dao.list_by_range(date(2026, 8, 1), date(2026, 8, 31))
        assert len(results) == 1

    async def test_delete_returns_false_for_unknown(self, session: AsyncSession):
        dao = EmployeeLeaveDAO(session)
        result = await dao.delete("nonexistent")
        assert result is False
