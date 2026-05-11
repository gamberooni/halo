from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from halo.infrastructure.database import Database

from halo.domain.appointments.models import (
    Appointment,
    AppointmentStatus,
    ConflictError,
)
from halo.domain.appointments.dao import AppointmentDAO
from halo.domain.availability.service import AvailabilityService
from halo.domain.employees.service import EmployeeService
from halo.domain.services.service import ServiceService


@dataclass
class AppointmentService:
    """Manages appointment lifecycle with conflict detection and notifications."""

    session: AsyncSession
    _dao: AppointmentDAO = field(init=False)
    _employee_svc: EmployeeService = field(init=False)
    _service_svc: ServiceService = field(init=False)
    _avail_svc: AvailabilityService = field(init=False)
    db: Database | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        self._dao = AppointmentDAO(self.session)
        self._employee_svc = EmployeeService(self.session)
        self._service_svc = ServiceService(self.session)
        self._avail_svc = AvailabilityService(self.session)

    async def create(
        self,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: str | None = None,
        employee_id: str | None = None,
        customer_id: str | None = None,
        service_id: str | None = None,
        outlet_id: str | None = None,
        pending_confirmation: bool = False,
        dry_run: bool = False,
    ) -> Appointment | ConflictError:
        conflicting = await self._dao.list_confirmed_in_range(
            start_time, end_time, employee_id=employee_id
        )
        if conflicting:
            return ConflictError(
                conflicting_appointment=conflicting[0],
                message=(
                    f"Time conflict with existing appointment "
                    f"'{conflicting[0].title}' "
                    f"({conflicting[0].start_time.strftime('%H:%M')}"
                    f"–{conflicting[0].end_time.strftime('%H:%M')})"
                ),
            )

        appointment = Appointment.new(
            title,
            start_time,
            end_time,
            description,
            employee_id=employee_id,
            customer_id=customer_id,
            service_id=service_id,
            outlet_id=outlet_id,
        )

        if pending_confirmation:
            appointment.status = AppointmentStatus.PENDING_CONFIRMATION

        if dry_run:
            appointment.status = AppointmentStatus.CONFIRMED
            return appointment

        result = await self._dao.create(appointment)

        if result.customer_id and result.status == AppointmentStatus.CONFIRMED:
            task = asyncio.create_task(_notify_booking_confirmation(result, self.db))
            task.add_done_callback(
                lambda t: (
                    _logger.error("Booking notification failed", exc_info=t.exception())
                    if t.exception()
                    else None
                )
            )

        return result

    async def confirm(self, appointment_id: str) -> Appointment:
        appointment = await self._dao.get_by_id(appointment_id)
        if appointment is None:
            raise ValueError(f"Appointment {appointment_id} not found")
        if appointment.status == AppointmentStatus.CANCELLED:
            raise ValueError(f"Appointment {appointment_id} is cancelled and cannot be confirmed")
        appointment.status = AppointmentStatus.CONFIRMED
        return await self._dao.update(appointment)

    async def cancel(
        self,
        appointment_id: str,
        dry_run: bool = False,
    ) -> Appointment:
        appointment = await self._dao.get_by_id(appointment_id)
        if appointment is None:
            raise ValueError(f"Appointment {appointment_id} not found")
        if appointment.status == AppointmentStatus.CANCELLED:
            raise ValueError(f"Appointment {appointment_id} is already cancelled")

        if dry_run:
            return appointment

        result = await self._dao.cancel(appointment_id)

        if result.customer_id:
            task = asyncio.create_task(_notify_booking_cancellation(result, self.db))
            task.add_done_callback(
                lambda t: (
                    _logger.error("Cancellation notification failed", exc_info=t.exception())
                    if t.exception()
                    else None
                )
            )

        return result

    async def update(
        self,
        appointment_id: str,
        title: str | None = None,
        description: str | None = None,
        start_time: datetime | None = None,
        employee_id: str | None = None,
        service_id: str | None = None,
        clear_employee: bool = False,
        dry_run: bool = False,
    ) -> Appointment | ConflictError:
        existing = await self._dao.get_by_id(appointment_id)
        if existing is None:
            raise ValueError(f"Appointment {appointment_id} not found")
        if existing.status == AppointmentStatus.CANCELLED:
            raise ValueError(f"Appointment {appointment_id} is cancelled and cannot be edited")

        new_end_time = existing.end_time

        if service_id is not None and service_id != existing.service_id:
            new_service = await self._service_svc.get(service_id)
            new_end_time = (
                start_time if start_time is not None else existing.start_time
            ) + timedelta(minutes=new_service.duration_minutes)
        elif start_time is not None:
            delta = start_time - existing.start_time
            new_end_time = existing.end_time + delta

        effective_start = start_time if start_time is not None else existing.start_time
        effective_employee_id = existing.employee_id

        if clear_employee:
            effective_svc_id = service_id if service_id is not None else existing.service_id
            if effective_svc_id is None:
                raise ValueError("Cannot auto-assign employee without a service on the appointment")
            capable = await self._employee_svc.list_capable_employees(effective_svc_id)
            assigned = False
            for emp in capable:
                slots = await self._avail_svc.check_slots(
                    effective_start, employee_id=emp.id, exclude_id=appointment_id
                )
                has_slot = any(s.start <= effective_start and s.end >= new_end_time for s in slots)
                if not has_slot:
                    continue
                effective_employee_id = emp.id
                assigned = True
                break
            if not assigned:
                return ConflictError(
                    conflicting_appointment=Appointment(
                        id="",
                        title="",
                        start_time=effective_start,
                        end_time=new_end_time,
                    ),
                    message="No employees are available for the selected service and time",
                )
        elif employee_id is not None and employee_id != existing.employee_id:
            await self._employee_svc.get(employee_id)
            effective_svc_id = service_id if service_id is not None else existing.service_id
            if effective_svc_id is not None:
                assigned_services = await self._employee_svc.list_services(employee_id)
                if effective_svc_id not in assigned_services:
                    raise ValueError(
                        f"Employee {employee_id} is not assigned to service {effective_svc_id}"
                    )
            effective_employee_id = employee_id

        conflicting = await self._dao.list_confirmed_in_range(
            effective_start,
            new_end_time,
            employee_id=effective_employee_id,
            exclude_id=appointment_id,
        )
        if conflicting:
            return ConflictError(
                conflicting_appointment=conflicting[0],
                message=(
                    f"Time conflict with existing appointment "
                    f"'{conflicting[0].title}' "
                    f"({conflicting[0].start_time.strftime('%H:%M')}"
                    f"–{conflicting[0].end_time.strftime('%H:%M')})"
                ),
            )

        updated = Appointment(
            id=existing.id,
            title=title if title is not None else existing.title,
            description=(description if description is not None else existing.description),
            start_time=effective_start,
            end_time=new_end_time,
            status=existing.status,
            employee_id=effective_employee_id,
            customer_id=existing.customer_id,
            service_id=(service_id if service_id is not None else existing.service_id),
            outlet_id=existing.outlet_id,
            reminder_sent=(False if start_time is not None else existing.reminder_sent),
            created_at=existing.created_at,
        )

        if dry_run:
            return updated

        return await self._dao.update(updated)

    async def list(
        self,
        start: datetime,
        end: datetime,
        employee_id: str | None = None,
        customer_id: str | None = None,
        service_id: str | None = None,
        outlet_id: str | None = None,
    ) -> list[Appointment]:
        return await self._dao.list_by_date_range(
            start,
            end,
            employee_id=employee_id,
            customer_id=customer_id,
            service_id=service_id,
            outlet_id=outlet_id,
        )


_logger = logging.getLogger(__name__)


async def _notify_booking_confirmation(appointment: Appointment, db: Database | None) -> None:
    if db is None:
        return
    try:
        await _do_notify_booking_confirmation(appointment, db)
    except Exception:
        _logger.exception("Failed to send booking confirmation notification")


async def _do_notify_booking_confirmation(appointment: Appointment, db: Database) -> None:
    from halo.domain.customers.dao import CustomerDAO
    from halo.domain.employees.dao import EmployeeDAO
    from halo.domain.services.dao import ServiceDAO
    from halo.integrations.meta._templates import (
        _send_booking_confirmation_template,
    )

    session = db.session()
    try:
        customer = await CustomerDAO(session).get_by_id(appointment.customer_id)
        if customer is None:
            return

        employee_name = "Staff"
        if appointment.employee_id:
            emp = await EmployeeDAO(session).get_by_id(appointment.employee_id)
            if emp:
                employee_name = emp.name

        service_name = appointment.title
        if appointment.service_id:
            svc = await ServiceDAO(session).get_by_id(appointment.service_id)
            if svc:
                service_name = svc.name
    finally:
        await session.close()

    await _send_booking_confirmation_template(appointment, customer, employee_name, service_name)


async def _notify_booking_cancellation(appointment: Appointment, db: Database | None) -> None:
    if db is None:
        return
    try:
        await _do_notify_booking_cancellation(appointment, db)
    except Exception:
        _logger.exception("Failed to send booking cancellation notification")


async def _do_notify_booking_cancellation(appointment: Appointment, db: Database) -> None:
    from halo.domain.customers.dao import CustomerDAO
    from halo.domain.services.dao import ServiceDAO
    from halo.integrations.meta._templates import (
        _send_booking_cancellation_template,
    )

    session = db.session()
    try:
        customer = await CustomerDAO(session).get_by_id(appointment.customer_id)
        if customer is None:
            return

        service_name = appointment.title
        if appointment.service_id:
            svc = await ServiceDAO(session).get_by_id(appointment.service_id)
            if svc:
                service_name = svc.name
    finally:
        await session.close()

    await _send_booking_cancellation_template(appointment, customer, service_name)


async def _do_notify_booking_confirmation(appointment: Appointment) -> None:
    from halo.api.deps import _get_db_instance
    from halo.domain.customers.dao import CustomerDAO
    from halo.domain.employees.dao import EmployeeDAO
    from halo.domain.services.dao import ServiceDAO
    from halo.integrations.meta._templates import (
        _send_booking_confirmation_template,
    )

    db = _get_db_instance()
    session = db.session()
    try:
        customer = await CustomerDAO(session).get_by_id(appointment.customer_id)
        if customer is None:
            return

        employee_name = "Staff"
        if appointment.employee_id:
            emp = await EmployeeDAO(session).get_by_id(appointment.employee_id)
            if emp:
                employee_name = emp.name

        service_name = appointment.title
        if appointment.service_id:
            svc = await ServiceDAO(session).get_by_id(appointment.service_id)
            if svc:
                service_name = svc.name
    finally:
        await session.close()

    await _send_booking_confirmation_template(appointment, customer, employee_name, service_name)


async def _notify_booking_cancellation(appointment: Appointment) -> None:
    try:
        await _do_notify_booking_cancellation(appointment)
    except Exception:
        _logger.exception("Failed to send booking cancellation notification")


async def _do_notify_booking_cancellation(appointment: Appointment) -> None:
    from halo.api.deps import _get_db_instance
    from halo.domain.customers.dao import CustomerDAO
    from halo.domain.services.dao import ServiceDAO
    from halo.integrations.meta._templates import (
        _send_booking_cancellation_template,
    )

    db = _get_db_instance()
    session = db.session()
    try:
        customer = await CustomerDAO(session).get_by_id(appointment.customer_id)
        if customer is None:
            return

        service_name = appointment.title
        if appointment.service_id:
            svc = await ServiceDAO(session).get_by_id(appointment.service_id)
            if svc:
                service_name = svc.name
    finally:
        await session.close()

    await _send_booking_cancellation_template(appointment, customer, service_name)
