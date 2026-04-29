from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from booking_agent.domain.appointments.models import ConflictError
from booking_agent.domain.availability.models import AvailabilityRule
from booking_agent.domain.employees.models import Employee
from booking_agent.domain.services.models import Service
from booking_agent.domain.smart_booking.service import SmartBookingService

TZ = timezone(timedelta(hours=8))


def _dt(hour: int, day: int = 28) -> datetime:
    return datetime(2026, 4, day, hour, 0, tzinfo=TZ)


class TestFindAvailableEmployees:
    async def test_returns_eligible_employees_with_slots(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
        rule_dao,
    ):
        emp = Employee.new("Alice", "alice@example.com")
        svc = Service.new("Haircut", duration_minutes=30)

        await employee_dao.create(emp)
        await service_dao.create(svc)
        await employee_dao.assign_service(emp.id, svc.id)
        rule = AvailabilityRule.new(1, "09:00", "17:00", employee_id=emp.id)
        await rule_dao.create(rule)

        results = await smart_booking_svc.find_available_employees(svc.id, _dt(0))
        assert len(results) == 1
        assert results[0].employee.id == emp.id
        assert len(results[0].slots) > 0

    async def test_employee_with_no_availability_excluded(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
    ):
        emp = Employee.new("Bob", "bob@example.com")
        svc = Service.new("Massage", duration_minutes=60)
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await employee_dao.assign_service(emp.id, svc.id)

        results = await smart_booking_svc.find_available_employees(svc.id, _dt(0))
        assert results == []

    async def test_unknown_service_raises(self, smart_booking_svc: SmartBookingService):
        with pytest.raises(ValueError, match="not found"):
            await smart_booking_svc.find_available_employees("nonexistent", _dt(0))

    async def test_employee_with_conflict_has_reduced_slots(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
        rule_dao,
    ):
        emp = Employee.new("Carol", "carol@example.com")
        svc = Service.new("Facial", duration_minutes=30)
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await employee_dao.assign_service(emp.id, svc.id)
        rule = AvailabilityRule.new(1, "09:00", "17:00", employee_id=emp.id)
        await rule_dao.create(rule)

        # book 14:00-14:30
        result = await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="c@example.com",
            customer_name="Cust",
            customer_phone=None,
            start_time=_dt(14),
        )
        assert not isinstance(result, ConflictError)

        availability = await smart_booking_svc.find_available_employees(svc.id, _dt(0))
        assert len(availability) == 1
        slots = availability[0].slots
        # 14:00–14:30 is booked, so slots should be 09:00–14:00 and 14:30–17:00
        assert len(slots) == 2
        slot_starts = [
            s.start.astimezone(TZ).replace(minute=0, second=0).hour for s in slots
        ]
        assert 9 in slot_starts
        # No slot should start exactly at 14:00
        exact_starts = [
            (s.start.astimezone(TZ).hour, s.start.astimezone(TZ).minute) for s in slots
        ]
        assert (14, 0) not in exact_starts


class TestSmartBook:
    async def test_successful_booking(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
        rule_dao,
    ):
        emp = Employee.new("Dave", "dave@example.com")
        svc = Service.new("Coloring", duration_minutes=90)
        rule = AvailabilityRule.new(1, "09:00", "17:00")
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await rule_dao.create(rule)
        await employee_dao.assign_service(emp.id, svc.id)

        result = await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="cust@example.com",
            customer_name="Customer",
            customer_phone=None,
            start_time=_dt(10),
        )
        assert not isinstance(result, ConflictError)
        assert result.employee_id == emp.id
        assert result.service_id == svc.id
        assert result.customer_id is not None
        # end_time = 10:00 + 90 min = 11:30
        assert result.end_time.astimezone(TZ).hour == 11
        assert result.end_time.astimezone(TZ).minute == 30

    async def test_conflict_returns_conflict_error(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
        rule_dao,
    ):
        emp = Employee.new("Eve", "eve@example.com")
        svc = Service.new("Trim", duration_minutes=30)
        rule = AvailabilityRule.new(1, "09:00", "17:00")
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await rule_dao.create(rule)
        await employee_dao.assign_service(emp.id, svc.id)

        await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="c1@example.com",
            customer_name="C1",
            customer_phone=None,
            start_time=_dt(10),
        )
        result = await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="c2@example.com",
            customer_name="C2",
            customer_phone=None,
            start_time=_dt(10),
        )
        assert isinstance(result, ConflictError)

    async def test_employee_not_assigned_raises(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
    ):
        emp = Employee.new("Frank", "frank@example.com")
        svc = Service.new("Pedicure", duration_minutes=60)
        await employee_dao.create(emp)
        await service_dao.create(svc)

        with pytest.raises(ValueError, match="not assigned"):
            await smart_booking_svc.book(
                service_id=svc.id,
                employee_id=emp.id,
                customer_email="c@example.com",
                customer_name="C",
                customer_phone=None,
                start_time=_dt(10),
            )

    async def test_dry_run_no_persist(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
        rule_dao,
        appt_dao,
    ):
        emp = Employee.new("Grace", "grace@example.com")
        svc = Service.new("Wax", duration_minutes=30)
        rule = AvailabilityRule.new(1, "09:00", "17:00")
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await rule_dao.create(rule)
        await employee_dao.assign_service(emp.id, svc.id)

        result = await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="c@example.com",
            customer_name="C",
            customer_phone=None,
            start_time=_dt(10),
            dry_run=True,
        )
        assert not isinstance(result, ConflictError)
        assert result.employee_id == emp.id
        appointments = await appt_dao.list_by_date_range(_dt(0), _dt(23))
        assert len(appointments) == 0

    async def test_get_or_create_customer(
        self,
        smart_booking_svc: SmartBookingService,
        employee_dao,
        service_dao,
        rule_dao,
        customer_dao,
    ):
        emp = Employee.new("Henry", "henry@example.com")
        svc = Service.new("Cut", duration_minutes=30)
        rule = AvailabilityRule.new(1, "09:00", "17:00")
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await rule_dao.create(rule)
        await employee_dao.assign_service(emp.id, svc.id)

        await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="repeat@example.com",
            customer_name="Repeat",
            customer_phone=None,
            start_time=_dt(10),
        )
        await smart_booking_svc.book(
            service_id=svc.id,
            employee_id=emp.id,
            customer_email="repeat@example.com",
            customer_name="Repeat",
            customer_phone=None,
            start_time=_dt(14),
        )
        customers = await customer_dao.list_all()
        assert len(customers) == 1
