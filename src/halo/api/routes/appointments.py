from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from halo.api.deps import (
    get_booking_service,
    get_chat_service,
    get_customer_service,
    get_employee_service,
    get_service_service,
    get_smart_booking_service,
    require_outlet_admin_or_admin,
    require_staff,
)
from halo.api.models.appointments import (
    AppointmentCreate,
    AppointmentListOut,
    AppointmentOut,
    AppointmentUpdate,
)
from halo.api.models.errors import ErrorDetail
from halo.domain.appointments.service import AppointmentService, ConflictError
from halo.domain.auth.models import User, UserRole
from halo.domain.chat.models import Platform
from halo.domain.chat.service import ChatService
from halo.domain.customers.models import Customer
from halo.domain.customers.service import CustomerService
from halo.domain.employees.models import Employee
from halo.domain.employees.service import EmployeeService
from halo.domain.services.models import Service
from halo.domain.services.service import ServiceService
from halo.domain.smart_booking.service import SmartBookingService

from halo.integrations.meta._templates import _send_booking_confirmation_template

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/appointments", tags=["appointments"], dependencies=[Depends(require_staff)]
)


def _make_response(out: AppointmentOut, dry_run: bool) -> JSONResponse:
    status_code = 200 if dry_run else 201
    return JSONResponse(content=out.model_dump(mode="json"), status_code=status_code)


@router.post("", responses={409: {"model": ErrorDetail}}, response_model=AppointmentOut)
async def create_appointment(
    body: AppointmentCreate,
    dry_run: bool = Query(False, description="Preview without persisting"),
    service: AppointmentService = Depends(get_booking_service),
    smart_booking: SmartBookingService = Depends(get_smart_booking_service),
    customer_svc: CustomerService = Depends(get_customer_service),
    employee_svc: EmployeeService = Depends(get_employee_service),
    current_user: User = Depends(require_staff),
):
    # Staff are read-only — they cannot create appointments
    if current_user.role == UserRole.STAFF:
        raise HTTPException(
            status_code=403,
            detail=ErrorDetail(
                code="FORBIDDEN",
                message="Staff accounts cannot create appointments",
            ).model_dump(),
        )

    outlet_id = body.outlet_id
    if outlet_id is None and body.employee_id is not None:
        outlet_id = await _resolve_outlet_for_employee(employee_svc, body.employee_id)

    if body.employee_id is None and body.service_id is not None:
        if not body.customer_email:
            raise HTTPException(
                status_code=400,
                detail=ErrorDetail(
                    code="MISSING_CUSTOMER",
                    message=("customer_email is required when using 'any employee' booking"),
                ).model_dump(),
            )
        result = await smart_booking.book_any(
            service_id=body.service_id,
            customer_email=body.customer_email,
            customer_name=body.customer_name or body.customer_email,
            start_time=body.start_time,
            customer_phone=body.customer_phone,
            outlet_id=outlet_id,
            dry_run=dry_run,
        )
        if isinstance(result, ConflictError):
            raise HTTPException(
                status_code=409,
                detail=ErrorDetail(code="CONFLICT", message=result.message).model_dump(),
            )
        out = AppointmentOut.from_domain(
            result,
            dry_run=dry_run,
            customer_name=body.customer_name or body.customer_email,
            customer_email=body.customer_email,
            customer_phone=body.customer_phone,
        )
        return _make_response(out, dry_run)

    customer_id = body.customer_id
    if customer_id is None and body.customer_email:
        cust = await customer_svc.get_or_create(
            name=body.customer_name or body.customer_email,
            email=body.customer_email,
            phone=body.customer_phone,
        )
        customer_id = cust.id

    result = await service.create(
        title=body.title,
        start_time=body.start_time,
        end_time=body.end_time,
        description=body.description,
        employee_id=body.employee_id,
        customer_id=customer_id,
        service_id=body.service_id,
        outlet_id=outlet_id,
        dry_run=dry_run,
    )

    if isinstance(result, ConflictError):
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=result.message).model_dump(),
        )

    out = AppointmentOut.from_domain(
        result,
        dry_run=dry_run,
        customer_name=body.customer_name or (body.customer_email if body.customer_email else None),
        customer_email=body.customer_email,
        customer_phone=body.customer_phone,
    )
    return _make_response(out, dry_run)


@router.get("")
async def list_appointments(
    start_date: datetime = Query(..., description="Start of date range"),
    end_date: datetime = Query(..., description="End of date range"),
    employee_id: str | None = Query(None, description="Filter by employee"),
    customer_id: str | None = Query(None, description="Filter by customer"),
    service_id: str | None = Query(None, description="Filter by service"),
    appointment_svc: AppointmentService = Depends(get_booking_service),
    employee_svc: EmployeeService = Depends(get_employee_service),
    customer_svc: CustomerService = Depends(get_customer_service),
    svc_svc: ServiceService = Depends(get_service_service),
    current_user=Depends(require_staff),
) -> AppointmentListOut:
    effective_employee_id = employee_id
    if current_user.role == UserRole.STAFF:
        if current_user.employee_id is None:
            raise HTTPException(
                status_code=403,
                detail="Staff account has no linked employee",
            )
        effective_employee_id = current_user.employee_id

    appointments = await appointment_svc.list(
        start_date,
        end_date,
        employee_id=effective_employee_id,
        customer_id=customer_id,
        service_id=service_id,
    )

    customer_ids = {a.customer_id for a in appointments if a.customer_id}
    employee_ids = {a.employee_id for a in appointments if a.employee_id}
    svc_ids = {a.service_id for a in appointments if a.service_id}

    async def _safe_get(svc, id: str) -> tuple[str, Customer | Employee | Service | None]:
        try:
            return id, await svc.get(id)
        except ValueError:
            return id, None

    customer_map: dict[str, Customer | None] = {}
    if customer_ids:
        results = await asyncio.gather(*[_safe_get(customer_svc, cid) for cid in customer_ids])
        customer_map = dict(results)

    employee_map: dict[str, Employee | None] = {}
    if employee_ids:
        results = await asyncio.gather(*[_safe_get(employee_svc, eid) for eid in employee_ids])
        employee_map = dict(results)

    service_map: dict[str, Service | None] = {}
    if svc_ids:
        results = await asyncio.gather(*[_safe_get(svc_svc, sid) for sid in svc_ids])
        service_map = dict(results)

    enriched = []
    for a in appointments:
        c = customer_map.get(a.customer_id) if a.customer_id else None
        e = employee_map.get(a.employee_id) if a.employee_id else None
        s = service_map.get(a.service_id) if a.service_id else None

        enriched.append(
            AppointmentOut.from_domain(
                a,
                customer_name=c.name if c else None,
                customer_email=c.email if c else None,
                customer_phone=c.phone if c else None,
                employee_name=e.name if e else None,
                service_name=s.name if s else None,
            )
        )

    return AppointmentListOut(appointments=enriched)


@router.delete("/{appointment_id}", responses={404: {"model": ErrorDetail}})
async def cancel_appointment(
    appointment_id: str,
    dry_run: bool = Query(False, description="Preview without persisting"),
    service: AppointmentService = Depends(get_booking_service),
) -> AppointmentOut:
    try:
        result = await service.cancel(appointment_id, dry_run=dry_run)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e

    return AppointmentOut.from_domain(result, dry_run=dry_run)


@router.post(
    "/{appointment_id}/confirm",
    dependencies=[Depends(require_outlet_admin_or_admin)],
    responses={404: {"model": ErrorDetail}},
)
async def confirm_appointment(
    appointment_id: str,
    background_tasks: BackgroundTasks,
    service: AppointmentService = Depends(get_booking_service),
    customer_svc: CustomerService = Depends(get_customer_service),
    employee_svc: EmployeeService = Depends(get_employee_service),
    svc_svc: ServiceService = Depends(get_service_service),
) -> AppointmentOut:
    try:
        result = await service.confirm(appointment_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e

    background_tasks.add_task(
        _notify_booking_confirmed,
        result,
        customer_svc,
        employee_svc,
        svc_svc,
    )

    return await _enrich_appointment(result, customer_svc, employee_svc, svc_svc)


@router.patch(
    "/{appointment_id}",
    responses={404: {"model": ErrorDetail}, 409: {"model": ErrorDetail}},
)
async def update_appointment(
    appointment_id: str,
    body: AppointmentUpdate,
    background_tasks: BackgroundTasks,
    dry_run: bool = Query(False, description="Preview without persisting"),
    service: AppointmentService = Depends(get_booking_service),
    chat_svc: ChatService = Depends(get_chat_service),
    customer_svc: CustomerService = Depends(get_customer_service),
    employee_svc: EmployeeService = Depends(get_employee_service),
    svc_svc: ServiceService = Depends(get_service_service),
) -> AppointmentOut:
    try:
        result = await service.update(
            appointment_id=appointment_id,
            title=body.title,
            description=body.description,
            start_time=body.start_time,
            employee_id=body.employee_id,
            service_id=body.service_id,
            clear_employee=body.clear_employee,
            dry_run=dry_run,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e

    if isinstance(result, ConflictError):
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=result.message).model_dump(),
        )

    if not dry_run:
        background_tasks.add_task(
            _notify_customer_update,
            result,
            chat_svc,
            customer_svc,
            employee_svc,
            svc_svc,
        )

    enriched = await _enrich_appointment(result, customer_svc, employee_svc, svc_svc)

    return enriched


async def _enrich_appointment(
    appointment,
    customer_svc: CustomerService,
    employee_svc: EmployeeService,
    svc_svc: ServiceService,
) -> AppointmentOut:
    customer_name = None
    customer_email = None
    customer_phone = None
    employee_name = None
    service_name = None

    if appointment.customer_id:
        try:
            c = await customer_svc.get(appointment.customer_id)
            customer_name = c.name
            customer_email = c.email
            customer_phone = c.phone
        except ValueError:
            pass

    if appointment.employee_id:
        try:
            e = await employee_svc.get(appointment.employee_id)
            employee_name = e.name
        except ValueError:
            pass

    if appointment.service_id:
        try:
            s = await svc_svc.get(appointment.service_id)
            service_name = s.name
        except ValueError:
            pass

    return AppointmentOut.from_domain(
        appointment,
        dry_run=False,
        customer_name=customer_name,
        customer_email=customer_email,
        customer_phone=customer_phone,
        employee_name=employee_name,
        service_name=service_name,
    )


async def _notify_booking_confirmed(
    appointment,
    customer_svc: CustomerService,
    employee_svc: EmployeeService,
    svc_svc: ServiceService,
) -> None:
    try:
        if not appointment.customer_id:
            return

        customer = await customer_svc.get(appointment.customer_id)
        if customer is None:
            return

        if not customer.phone:
            return

        employee_name = "Staff"
        if appointment.employee_id:
            try:
                e = await employee_svc.get(appointment.employee_id)
                employee_name = e.name
            except Exception:
                logger.exception("Failed to fetch employee for confirmation notification")

        service_name = appointment.title
        if appointment.service_id:
            try:
                s = await svc_svc.get(appointment.service_id)
                service_name = s.name
            except Exception:
                logger.exception("Failed to fetch service for confirmation notification")

        await _send_booking_confirmation_template(
            appointment, customer, employee_name, service_name
        )
        logger.info(
            "Booking confirmed notification sent for appointment %s to customer %s",
            appointment.id,
            customer.name,
        )
    except Exception:
        logger.exception("Confirmation notification failed for appointment %s", appointment.id)


async def _notify_customer_update(
    appointment,
    chat_svc: ChatService,
    customer_svc: CustomerService,
    employee_svc: EmployeeService,
    svc_svc: ServiceService,
) -> None:
    try:
        await _do_notify_customer_update(appointment, chat_svc, customer_svc, employee_svc, svc_svc)
    except Exception:
        logger.exception("Notification failed for appointment %s", appointment.id)


async def _do_notify_customer_update(
    appointment,
    chat_svc: ChatService,
    customer_svc: CustomerService,
    employee_svc: EmployeeService,
    svc_svc: ServiceService,
) -> None:
    if not appointment.customer_id:
        return

    try:
        customer = await customer_svc.get(appointment.customer_id)
    except Exception:
        logger.exception("Failed to fetch customer for update notification")
        customer = None

    try:
        conversations = await chat_svc.list_by_customer(appointment.customer_id)
    except Exception:
        logger.exception("Failed to look up conversations for notification")
        return

    if not conversations:
        return

    most_recent = conversations[0]

    notification_platform = (
        customer.preferred_channel
        if customer and customer.preferred_channel is not None
        else most_recent.platform
    )

    if notification_platform == Platform.WEB:
        return

    employee_name = "Staff"
    if appointment.employee_id:
        try:
            e = await employee_svc.get(appointment.employee_id)
            employee_name = e.name
        except Exception:
            logger.exception("Failed to fetch employee for update notification")

    service_name = appointment.title
    if appointment.service_id:
        try:
            s = await svc_svc.get(appointment.service_id)
            service_name = s.name
        except Exception:
            logger.exception("Failed to fetch service for update notification")

    if notification_platform in (Platform.WHATSAPP, Platform.MESSENGER, Platform.INSTAGRAM):
        if customer is None:
            return

        logger.info(
            "Sending appointment_updated notification via %s to customer %s: "
            "service=%s, time=%s, employee=%s",
            notification_platform,
            customer.name,
            service_name,
            appointment.start_time.isoformat(),
            employee_name,
        )

        from halo.integrations.meta._templates import (
            _send_appointment_updated_template,
        )

        await _send_appointment_updated_template(
            appointment,
            customer,
            old_start_time=None,
            old_end_time=None,
            platform=notification_platform,
            employee_name=employee_name,
            service_name=service_name,
        )


async def _resolve_outlet_for_employee(
    employee_svc: EmployeeService, employee_id: str
) -> str | None:
    try:
        emp = await employee_svc.get(employee_id)
        if emp.outlet_ids:
            return emp.outlet_ids[0]
    except ValueError:
        pass
    return None
