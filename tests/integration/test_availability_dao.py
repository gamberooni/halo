from __future__ import annotations

from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.availability.dao import EmployeeScheduleDAO, AvailabilityOverrideDAO
from booking_agent.domain.availability.models import EmployeeSchedule, AvailabilityOverride
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.models import Employee


@pytest_asyncio.fixture
async def emp_id(session: AsyncSession) -> str:
    dao = EmployeeDAO(session)
    emp = Employee.new(name="DAO Test", email="dao@test.com")
    await dao.create(emp)
    return emp.id


class TestEmployeeScheduleDAO:
    async def test_create_persists_row(self, session: AsyncSession, emp_id: str):
        dao = EmployeeScheduleDAO(session)
        schedule = EmployeeSchedule.new(
            employee_id=emp_id,
            date=date(2026, 6, 1),
            start_time="09:00",
            end_time="17:00",
        )
        result = await dao.create(schedule)
        assert result.id == schedule.id

        entries = await dao.list_by_range(date(2026, 6, 1), date(2026, 6, 1))
        assert len(entries) == 1
        assert entries[0].employee_id == emp_id

    async def test_duplicate_raises_value_error(self, session: AsyncSession, emp_id: str):
        dao = EmployeeScheduleDAO(session)
        schedule = EmployeeSchedule.new(
            employee_id=emp_id,
            date=date(2026, 6, 1),
            start_time="09:00",
            end_time="17:00",
        )
        await dao.create(schedule)
        dup = EmployeeSchedule.new(
            employee_id=emp_id,
            date=date(2026, 6, 1),
            start_time="09:00",
            end_time="17:00",
        )
        with pytest.raises(ValueError):
            await dao.create(dup)

    async def test_list_by_range_filters_by_date(self, session: AsyncSession, emp_id: str):
        dao = EmployeeScheduleDAO(session)
        await dao.create(EmployeeSchedule.new(emp_id, date(2026, 6, 1), "09:00", "17:00"))
        await dao.create(EmployeeSchedule.new(emp_id, date(2026, 6, 5), "09:00", "17:00"))
        await dao.create(EmployeeSchedule.new(emp_id, date(2026, 6, 10), "09:00", "17:00"))

        entries = await dao.list_by_range(date(2026, 6, 1), date(2026, 6, 7))
        assert len(entries) == 2
        assert entries[0].date == date(2026, 6, 1)
        assert entries[1].date == date(2026, 6, 5)

    async def test_list_by_range_filters_by_employee(self, session: AsyncSession, emp_id: str):
        emp_dao = EmployeeDAO(session)
        emp_b = Employee.new(name="Emp B", email="empb@test.com")
        await emp_dao.create(emp_b)

        dao = EmployeeScheduleDAO(session)
        await dao.create(EmployeeSchedule.new(emp_id, date(2026, 6, 1), "09:00", "17:00"))
        await dao.create(EmployeeSchedule.new(emp_b.id, date(2026, 6, 1), "09:00", "17:00"))

        entries = await dao.list_by_range(date(2026, 6, 1), date(2026, 6, 7), employee_id=emp_id)
        assert len(entries) == 1
        assert entries[0].employee_id == emp_id

    async def test_delete_returns_false_for_unknown(self, session: AsyncSession):
        dao = EmployeeScheduleDAO(session)
        result = await dao.delete("nonexistent")
        assert result is False


class TestAvailabilityOverrideDAO:
    async def test_create_day_off_override(self, session: AsyncSession, emp_id: str):
        dao = AvailabilityOverrideDAO(session)
        override = AvailabilityOverride.new(
            employee_id=emp_id,
            date=date(2026, 6, 3),
            is_day_off=True,
        )
        result = await dao.create(override)
        assert result.is_day_off is True
        assert result.start_time is None

    async def test_create_partial_window_override(self, session: AsyncSession, emp_id: str):
        dao = AvailabilityOverrideDAO(session)
        override = AvailabilityOverride.new(
            employee_id=emp_id,
            date=date(2026, 6, 4),
            is_day_off=False,
            start_time="13:00",
            end_time="17:00",
        )
        result = await dao.create(override)
        assert result.start_time == "13:00"
        assert result.end_time == "17:00"

    async def test_duplicate_employee_date_raises(self, session: AsyncSession, emp_id: str):
        dao = AvailabilityOverrideDAO(session)
        await dao.create(AvailabilityOverride.new(emp_id, date(2026, 6, 3), is_day_off=True))
        dup = AvailabilityOverride.new(emp_id, date(2026, 6, 3), is_day_off=True)
        with pytest.raises(ValueError):
            await dao.create(dup)

    async def test_get_for_date_returns_none_when_missing(self, session: AsyncSession, emp_id: str):
        dao = AvailabilityOverrideDAO(session)
        result = await dao.get_for_date(emp_id, date(2026, 6, 1))
        assert result is None

    async def test_get_for_date_returns_override(self, session: AsyncSession, emp_id: str):
        dao = AvailabilityOverrideDAO(session)
        await dao.create(AvailabilityOverride.new(emp_id, date(2026, 6, 5), is_day_off=True))
        result = await dao.get_for_date(emp_id, date(2026, 6, 5))
        assert result is not None
        assert result.is_day_off is True

    async def test_list_by_range_respects_date_bounds(self, session: AsyncSession, emp_id: str):
        dao = AvailabilityOverrideDAO(session)
        await dao.create(AvailabilityOverride.new(emp_id, date(2026, 6, 1), is_day_off=True))
        await dao.create(AvailabilityOverride.new(emp_id, date(2026, 6, 5), is_day_off=True))
        await dao.create(AvailabilityOverride.new(emp_id, date(2026, 6, 10), is_day_off=True))

        entries = await dao.list_by_range(date(2026, 6, 1), date(2026, 6, 5))
        assert len(entries) == 2
