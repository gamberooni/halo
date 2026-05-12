from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.appointments.models import Appointment, AppointmentStatus
from halo.exceptions import ConflictError, NotFoundError
from halo.infrastructure.orm import Appointment as AppointmentORM


@dataclass
class AppointmentDAO:
    """CRUD operations for appointment records."""

    session: AsyncSession

    async def create(self, appointment: Appointment) -> Appointment:
        self.session.add(appointment.to_orm())
        await self.session.commit()
        return appointment

    async def get_by_id(self, appointment_id: str) -> Appointment | None:
        row = await self.session.get(AppointmentORM, appointment_id)
        return _from_row(row) if row else None

    async def list_by_date_range(
        self,
        start: datetime,
        end: datetime,
        employee_id: str | None = None,
        customer_id: str | None = None,
        service_id: str | None = None,
        outlet_id: str | None = None,
    ) -> list[Appointment]:
        stmt = (
            select(AppointmentORM)
            .where(AppointmentORM.start_time >= start)
            .where(AppointmentORM.start_time <= end)
            .order_by(AppointmentORM.start_time)
        )
        if employee_id is not None:
            stmt = stmt.where(AppointmentORM.employee_id == employee_id)
        if customer_id is not None:
            stmt = stmt.where(AppointmentORM.customer_id == customer_id)
        if service_id is not None:
            stmt = stmt.where(AppointmentORM.service_id == service_id)
        if outlet_id is not None:
            stmt = stmt.where(AppointmentORM.outlet_id == outlet_id)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_from_row(r) for r in rows]

    async def list_confirmed_in_range(
        self,
        start: datetime,
        end: datetime,
        employee_id: str | None = None,
        exclude_id: str | None = None,
    ) -> list[Appointment]:
        stmt = (
            select(AppointmentORM)
            .where(
                AppointmentORM.status.in_(
                    [
                        AppointmentStatus.CONFIRMED.value,
                        AppointmentStatus.PENDING_CONFIRMATION.value,
                    ]
                )
            )
            .where(AppointmentORM.start_time < end)
            .where(AppointmentORM.end_time > start)
            .order_by(AppointmentORM.start_time)
        )
        if employee_id is not None:
            stmt = stmt.where(AppointmentORM.employee_id == employee_id)
        if exclude_id is not None:
            stmt = stmt.where(AppointmentORM.id != exclude_id)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_from_row(r) for r in rows]

    async def update(self, appointment: Appointment) -> Appointment:
        row = await self.session.get(AppointmentORM, appointment.id)
        if row is None:
            raise NotFoundError(f"Appointment {appointment.id} not found")
        row.title = appointment.title
        row.description = appointment.description
        row.start_time = appointment.start_time
        row.end_time = appointment.end_time
        row.status = appointment.status
        row.employee_id = appointment.employee_id
        row.service_id = appointment.service_id
        row.outlet_id = appointment.outlet_id
        row.reminder_sent = appointment.reminder_sent
        await self.session.commit()
        return appointment

    async def list_by_service_id(
        self, service_id: str, exclude_cancelled: bool = False
    ) -> list[Appointment]:
        stmt = (
            select(AppointmentORM)
            .where(AppointmentORM.service_id == service_id)
            .order_by(AppointmentORM.start_time)
        )
        if exclude_cancelled:
            stmt = stmt.where(AppointmentORM.status != AppointmentStatus.CANCELLED.value)
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]

    async def cancel(self, appointment_id: str) -> Appointment:
        appointment = await self.get_by_id(appointment_id)
        if appointment is None:
            raise NotFoundError(f"Appointment {appointment_id} not found")
        if appointment.status == AppointmentStatus.CANCELLED:
            raise ConflictError(f"Appointment {appointment_id} is already cancelled")
        appointment.status = AppointmentStatus.CANCELLED
        return await self.update(appointment)


def _from_row(row: AppointmentORM) -> Appointment:
    return Appointment(
        id=row.id,
        title=row.title,
        description=row.description,
        start_time=row.start_time,
        end_time=row.end_time,
        status=AppointmentStatus(row.status),
        employee_id=row.employee_id,
        customer_id=row.customer_id,
        service_id=row.service_id,
        outlet_id=row.outlet_id,
        reminder_sent=row.reminder_sent,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
