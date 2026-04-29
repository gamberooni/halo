from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.availability.dao import AvailabilityRuleDAO
from booking_agent.domain.availability.models import AvailabilityRule
from booking_agent.domain.availability.service import AvailabilityService
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.models import Employee
from booking_agent.domain.services.dao import ServiceDAO
from booking_agent.domain.services.models import Service
from booking_agent.infrastructure.orm import AvailabilityRuleService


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
            select(AvailabilityRuleService).where(
                AvailabilityRuleService.rule_id == rule.id
            )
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
            select(AvailabilityRuleService).where(
                AvailabilityRuleService.rule_id == rule.id
            )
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
        rule = await avail_svc.add_rule(
            day_of_week=1, start_time="09:00", end_time="17:00"
        )
        assert rule.employee_id is None
        assert rule.service_ids == []
