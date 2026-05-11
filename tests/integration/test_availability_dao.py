from __future__ import annotations

from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from halo.domain.availability.dao import (
    AvailabilityRuleDAO,
    EmployeeScheduleDAO,
    AvailabilityOverrideDAO,
)
from halo.domain.availability.models import (
    AvailabilityRule,
    EmployeeSchedule,
    AvailabilityOverride,
)
from halo.exceptions import ConflictError
from halo.domain.availability.service import AvailabilityService
from halo.domain.employees.dao import EmployeeDAO
from halo.domain.employees.models import Employee
from halo.domain.services.dao import ServiceDAO
from halo.domain.services.models import Service
from halo.infrastructure.orm import AvailabilityRuleService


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
        with pytest.raises(ConflictError):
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
        with pytest.raises(ConflictError):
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


async def _make_employee(session: AsyncSession, name: str = "Alice") -> Employee:
    dao = EmployeeDAO(session=session)
    emp = Employee.new(name=name, email=f"{name.lower()}@example.com")
    return await dao.create(emp)


async def _make_service(session: AsyncSession, name: str = "Classic Facial") -> Service:
    dao = ServiceDAO(session=session)
    svc = Service.new(name=name, duration_minutes=60)
    return await dao.create(svc)


class TestAvailabilityRuleDAOServiceIds:
    async def test_create_with_service_ids_inserts_junction_rows(
        self, rule_dao: AvailabilityRuleDAO, session: AsyncSession
    ) -> None:
        emp = await _make_employee(session)
        svc1 = await _make_service(session, "Classic Facial")
        svc2 = await _make_service(session, "LED Therapy")

        rule = AvailabilityRule.new(
            day_of_week=0,
            start_time="09:00",
            end_time="13:00",
            employee_id=emp.id,
            service_ids=[svc1.id, svc2.id],
        )
        await rule_dao.create(rule)

        result = await session.execute(
            select(AvailabilityRuleService).where(AvailabilityRuleService.rule_id == rule.id)
        )
        rows = result.scalars().all()
        assert {r.service_id for r in rows} == {svc1.id, svc2.id}

    async def test_list_all_returns_service_ids_per_rule(
        self, rule_dao: AvailabilityRuleDAO, session: AsyncSession
    ) -> None:
        emp = await _make_employee(session)
        svc1 = await _make_service(session, "Classic Facial")
        svc2 = await _make_service(session, "LED Therapy")

        rule_with_services = AvailabilityRule.new(
            day_of_week=0,
            start_time="09:00",
            end_time="13:00",
            employee_id=emp.id,
            service_ids=[svc1.id, svc2.id],
        )
        rule_without_services = AvailabilityRule.new(
            day_of_week=1,
            start_time="09:00",
            end_time="17:00",
        )
        await rule_dao.create(rule_with_services)
        await rule_dao.create(rule_without_services)

        rules = await rule_dao.list_all()
        assert len(rules) == 2

        by_id = {r.id: r for r in rules}
        assert set(by_id[rule_with_services.id].service_ids) == {svc1.id, svc2.id}
        assert by_id[rule_without_services.id].service_ids == []

    async def test_list_all_returns_empty_service_ids_for_global_rule(
        self, rule_dao: AvailabilityRuleDAO
    ) -> None:
        rule = AvailabilityRule.new(day_of_week=2, start_time="10:00", end_time="16:00")
        await rule_dao.create(rule)

        rules = await rule_dao.list_all()
        assert len(rules) == 1
        assert rules[0].service_ids == []
        assert rules[0].employee_id is None

    async def test_list_all_returns_employee_id(
        self, rule_dao: AvailabilityRuleDAO, session: AsyncSession
    ) -> None:
        emp = await _make_employee(session)
        rule = AvailabilityRule.new(
            day_of_week=0, start_time="09:00", end_time="12:00", employee_id=emp.id
        )
        await rule_dao.create(rule)

        rules = await rule_dao.list_all()
        assert rules[0].employee_id == emp.id

    async def test_delete_rule_cascades_service_associations(
        self, rule_dao: AvailabilityRuleDAO, session: AsyncSession
    ) -> None:
        emp = await _make_employee(session)
        svc = await _make_service(session)

        rule = AvailabilityRule.new(
            day_of_week=0,
            start_time="09:00",
            end_time="13:00",
            employee_id=emp.id,
            service_ids=[svc.id],
        )
        await rule_dao.create(rule)

        await rule_dao.delete(rule.id)

        result = await session.execute(
            select(AvailabilityRuleService).where(AvailabilityRuleService.rule_id == rule.id)
        )
        assert result.scalars().all() == []


class TestAvailabilityServiceAddRule:
    async def test_add_rule_with_employee_and_service_ids(
        self, avail_svc: AvailabilityService, session: AsyncSession
    ) -> None:
        emp = await _make_employee(session)
        svc = await _make_service(session)

        rule = await avail_svc.add_rule(
            day_of_week=0,
            start_time="10:00",
            end_time="14:00",
            employee_id=emp.id,
            service_ids=[svc.id],
        )

        assert rule.employee_id == emp.id
        assert rule.service_ids == [svc.id]

    async def test_add_global_rule_has_empty_service_ids(
        self, avail_svc: AvailabilityService
    ) -> None:
        rule = await avail_svc.add_rule(day_of_week=1, start_time="09:00", end_time="17:00")
        assert rule.employee_id is None
        assert rule.service_ids == []
