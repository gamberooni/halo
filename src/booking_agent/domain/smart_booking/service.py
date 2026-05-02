from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.appointments.models import Appointment, ConflictError
from booking_agent.domain.appointments.service import AppointmentService
from booking_agent.domain.availability.service import AvailabilityService
from booking_agent.domain.customers.service import CustomerService
from booking_agent.domain.employees.service import EmployeeService
from booking_agent.domain.services.service import ServiceService
from booking_agent.domain.smart_booking.models import EmployeeAvailability


@dataclass
class SmartBookingService:
    session: AsyncSession
    _employee_svc: EmployeeService = field(init=False)
    _service_svc: ServiceService = field(init=False)
    _avail_svc: AvailabilityService = field(init=False)
    _customer_svc: CustomerService = field(init=False)
    _appt_svc: AppointmentService = field(init=False)

    def __post_init__(self) -> None:
        self._employee_svc = EmployeeService(self.session)
        self._service_svc = ServiceService(self.session)
        self._avail_svc = AvailabilityService(self.session)
        self._customer_svc = CustomerService(self.session)
        self._appt_svc = AppointmentService(self.session)

    async def find_available_employees(
        self, service_id: str, date: datetime
    ) -> list[EmployeeAvailability]:
        # raises ValueError if service not found
        await self._service_svc.get(service_id)

        employees = await self._employee_svc.list_capable_employees(service_id)

        results: list[EmployeeAvailability] = []
        for employee in employees:
            slots = await self._avail_svc.check_slots(date, employee_id=employee.id)
            if slots:
                results.append(EmployeeAvailability(employee=employee, slots=slots))

        return results

    async def book_any(
        self,
        service_id: str,
        customer_email: str,
        customer_name: str,
        start_time: datetime,
        customer_phone: str | None = None,
        outlet_id: str | None = None,
        pending_confirmation: bool = False,
        dry_run: bool = False,
    ) -> Appointment | ConflictError:
        service = await self._service_svc.get(service_id)
        end_time = start_time + timedelta(minutes=service.duration_minutes)

        customer = await self._customer_svc.get_or_create(
            name=customer_name, email=customer_email, phone=customer_phone
        )

        available = await self.find_available_employees(service_id, start_time)

        for ea in available:
            has_slot = any(s.start <= start_time and s.end >= end_time for s in ea.slots)
            if not has_slot:
                continue

            result = await self._appt_svc.create(
                title=service.name,
                start_time=start_time,
                end_time=end_time,
                employee_id=ea.employee.id,
                customer_id=customer.id,
                service_id=service.id,
                outlet_id=outlet_id,
                pending_confirmation=pending_confirmation,
                dry_run=dry_run,
            )
            if not isinstance(result, ConflictError):
                return result

        return ConflictError(
            conflicting_appointment=Appointment(
                id="",
                title="",
                start_time=start_time,
                end_time=end_time,
            ),
            message=(
                f"No employees are available for '{service.name}' at {start_time.strftime('%H:%M')}"
            ),
        )

    async def book(
        self,
        service_id: str,
        employee_id: str,
        customer_email: str,
        customer_name: str,
        customer_phone: str | None,
        start_time: datetime,
        outlet_id: str | None = None,
        pending_confirmation: bool = False,
        dry_run: bool = False,
    ) -> Appointment | ConflictError:
        service = await self._service_svc.get(service_id)
        employee = await self._employee_svc.get(employee_id)

        assigned = await self._employee_svc.list_services(employee_id)
        if service_id not in assigned:
            raise ValueError(f"Employee {employee_id} is not assigned to service {service_id}")

        end_time = start_time + timedelta(minutes=service.duration_minutes)

        customer = await self._customer_svc.get_or_create(
            name=customer_name, email=customer_email, phone=customer_phone
        )

        return await self._appt_svc.create(
            title=service.name,
            start_time=start_time,
            end_time=end_time,
            employee_id=employee.id,
            customer_id=customer.id,
            service_id=service.id,
            outlet_id=outlet_id,
            pending_confirmation=pending_confirmation,
            dry_run=dry_run,
        )

        return await self._appt_svc.create(
            title=service.name,
            start_time=start_time,
            end_time=end_time,
            employee_id=employee.id,
            customer_id=customer.id,
            service_id=service.id,
            dry_run=dry_run,
        )
