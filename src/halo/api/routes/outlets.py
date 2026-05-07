from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.api.deps import (
    get_db,
    get_outlet_service,
    get_closure_service,
    get_booking_service,
    require_admin,
    require_outlet_admin_or_admin,
    require_staff,
)
from halo.api.models.closures import ClosureCreate, ClosureOut
from halo.api.models.errors import ErrorDetail
from halo.api.models.outlet_services import OutletServiceOut
from halo.api.models.outlets import OutletCreate, OutletOut, OutletUpdate
from halo.domain.closures.models import ClosureType
from halo.domain.closures.service import BusinessClosureService
from halo.domain.outlets.outlet_service_dao import OutletServiceDAO
from halo.domain.outlets.service import OutletService
from halo.infrastructure.orm import Service as ServiceORM
from halo.infrastructure.orm import User as UserORM
from halo.infrastructure.orm import Employee as EmployeeORM
from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM

router = APIRouter(prefix="/outlets", tags=["outlets"])


async def _outlet_admin_email(outlet_id: str, db: AsyncSession) -> str | None:
    """Return the email of the outlet_admin user linked to this outlet, if any."""
    stmt = (
        select(UserORM.email)
        .join(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
        .join(EmployeeOutletORM, EmployeeORM.id == EmployeeOutletORM.employee_id)
        .where(EmployeeOutletORM.outlet_id == outlet_id)
        .where(UserORM.role == "outlet_admin")
        .where(UserORM.is_active.is_(True))
        .limit(1)
    )
    result = await db.execute(stmt)
    row = result.first()
    return row[0] if row else None


@router.get("", dependencies=[Depends(require_staff)])
async def list_outlets(
    include_inactive: bool = False,
    service: OutletService = Depends(get_outlet_service),
    db: AsyncSession = Depends(get_db),
) -> list[OutletOut]:
    outlets = await service.list_all(include_inactive=include_inactive)
    result = []
    for o in outlets:
        admin_email = await _outlet_admin_email(o.id, db)
        result.append(OutletOut.from_domain(o, outlet_admin_email=admin_email))
    return result


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
async def create_outlet(
    body: OutletCreate,
    service: OutletService = Depends(get_outlet_service),
) -> OutletOut:
    try:
        outlet = await service.create(name=body.name, address=body.address, phone=body.phone)
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return OutletOut.from_domain(outlet)


@router.get("/{outlet_id}", dependencies=[Depends(require_admin)])
async def get_outlet(
    outlet_id: str,
    service: OutletService = Depends(get_outlet_service),
    db: AsyncSession = Depends(get_db),
) -> OutletOut:
    try:
        outlet = await service.get(outlet_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    admin_email = await _outlet_admin_email(outlet_id, db)
    return OutletOut.from_domain(outlet, outlet_admin_email=admin_email)


@router.patch("/{outlet_id}", dependencies=[Depends(require_admin)])
async def update_outlet(
    outlet_id: str,
    body: OutletUpdate,
    service: OutletService = Depends(get_outlet_service),
    db: AsyncSession = Depends(get_db),
) -> OutletOut:
    try:
        outlet = await service.update(
            outlet_id,
            name=body.name,
            address=body.address,
            phone=body.phone,
            is_active=body.is_active,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    admin_email = await _outlet_admin_email(outlet_id, db)
    return OutletOut.from_domain(outlet, outlet_admin_email=admin_email)


@router.post(
    "/{outlet_id}/employees/{employee_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
async def assign_employee(
    outlet_id: str,
    employee_id: str,
    service: OutletService = Depends(get_outlet_service),
) -> None:
    try:
        await service.assign_employee(outlet_id, employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e


@router.delete(
    "/{outlet_id}/employees/{employee_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
async def unassign_employee(
    outlet_id: str,
    employee_id: str,
    service: OutletService = Depends(get_outlet_service),
) -> None:
    try:
        removed = await service.unassign_employee(outlet_id, employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    if not removed:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND",
                message=f"Assignment not found for outlet {outlet_id} and employee {employee_id}",
            ).model_dump(),
        )


@router.get("/{outlet_id}/employees", dependencies=[Depends(require_admin)])
async def list_outlet_employees(
    outlet_id: str,
    service: OutletService = Depends(get_outlet_service),
) -> list[str]:
    return await service.list_employee_ids(outlet_id)


@router.get("/{outlet_id}/customers")
async def list_outlet_customers(
    outlet_id: str,
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_staff),
):
    await _verify_outlet_access(outlet_id, current_user)

    from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM
    from halo.infrastructure.orm import Appointment as AppointmentORM
    from halo.infrastructure.orm import Customer as CustomerORM

    # For staff: scope to only customers who have had appointments with *this* employee
    if current_user.role == "staff" and current_user.employee_id:
        cust_result = await session.execute(
            select(CustomerORM)
            .distinct()
            .join(AppointmentORM, CustomerORM.id == AppointmentORM.customer_id)
            .where(AppointmentORM.employee_id == current_user.employee_id)
            .order_by(CustomerORM.name)
        )
        from halo.api.models.customers import CustomerOut
        from halo.domain.customers.dao import _from_row as _customer_from_row

        return [
            CustomerOut.from_domain(_customer_from_row(row)) for row in cust_result.scalars().all()
        ]

    outlet_emp_result = await session.execute(
        select(EmployeeOutletORM.employee_id).where(EmployeeOutletORM.outlet_id == outlet_id)
    )
    outlet_employee_ids = list(outlet_emp_result.scalars().all())

    if not outlet_employee_ids:
        return []

    cust_result = await session.execute(
        select(CustomerORM)
        .distinct()
        .join(AppointmentORM, CustomerORM.id == AppointmentORM.customer_id)
        .where(AppointmentORM.employee_id.in_(outlet_employee_ids))
        .order_by(CustomerORM.name)
    )
    from halo.api.models.customers import CustomerOut
    from halo.domain.customers.dao import _from_row as _customer_from_row

    return [CustomerOut.from_domain(_customer_from_row(row)) for row in cust_result.scalars().all()]


@router.get("/{outlet_id}/conversations")
async def list_outlet_conversations(
    outlet_id: str,
    status: str | None = Query(None, description="Comma-separated conversation statuses"),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
):
    await _verify_outlet_access(outlet_id, current_user)

    from halo.domain.chat.service import ChatService
    from halo.domain.chat.models import ConversationStatus
    from halo.api.models.chat import ConversationOut
    from halo.domain.customers.dao import CustomerDAO
    from halo.infrastructure.orm import Outlet as OutletORM

    chat_svc = ChatService(session=session)
    if status is not None:
        statuses = [ConversationStatus(s.strip()) for s in status.split(",")]
        conversations = await chat_svc.list_by_outlet_and_statuses(outlet_id, statuses)
    else:
        conversations = await chat_svc.list_by_outlet(outlet_id)

    outlet_row = await session.get(OutletORM, outlet_id)
    outlet_name = outlet_row.name if outlet_row else None

    customer_dao = CustomerDAO(session=session)
    results = []
    for conv in conversations:
        customer = await customer_dao.get_by_id(conv.customer_id)
        results.append(
            ConversationOut.from_domain(
                conv,
                customer_name=customer.name if customer else None,
                customer_email=customer.email if customer else None,
                customer_phone=customer.phone if customer else None,
                outlet_name=outlet_name,
            )
        )
    return results


@router.post("/{outlet_id}/closures", status_code=201, dependencies=[Depends(require_admin)])
async def create_closure(
    outlet_id: str,
    body: ClosureCreate,
    closure_service: BusinessClosureService = Depends(get_closure_service),
) -> ClosureOut:
    try:
        closure = await closure_service.add_closure(
            outlet_id=outlet_id,
            from_datetime=body.from_datetime,
            to_datetime=body.to_datetime,
            name=body.name,
            closure_type=ClosureType(body.closure_type),
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return ClosureOut.from_domain(closure)


@router.get("/{outlet_id}/closures", dependencies=[Depends(require_admin)])
async def list_closures(
    outlet_id: str,
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    closure_service: BusinessClosureService = Depends(get_closure_service),
) -> list[ClosureOut]:
    closures = await closure_service.list_by_range(outlet_id, from_date, to_date)
    return [ClosureOut.from_domain(c) for c in closures]


@router.delete(
    "/{outlet_id}/closures/{closure_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
async def delete_closure(
    outlet_id: str,
    closure_id: str,
    closure_service: BusinessClosureService = Depends(get_closure_service),
) -> None:
    deleted = await closure_service.delete(closure_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Closure {closure_id} not found"
            ).model_dump(),
        )


async def _verify_outlet_access(outlet_id: str, current_user) -> None:
    if current_user.role in ("outlet_admin", "staff"):
        if outlet_id not in current_user.outlet_ids:
            raise HTTPException(
                status_code=403,
                detail=ErrorDetail(
                    code="FORBIDDEN",
                    message="You do not have access to this outlet",
                ).model_dump(),
            )


@router.get("/{outlet_id}/appointments")
async def list_outlet_appointments(
    outlet_id: str,
    start_date: datetime = Query(..., description="Start of date range"),
    end_date: datetime = Query(..., description="End of date range"),
    employee_id: str | None = Query(None, description="Filter by employee"),
    appointment_svc=Depends(get_booking_service),
    current_user=Depends(require_staff),
    session: AsyncSession = Depends(get_db),
):
    if current_user.role == "admin" or current_user.role == "outlet_admin":
        await _verify_outlet_access(outlet_id, current_user)
    elif current_user.role == "staff":
        if current_user.employee_id is None:
            raise HTTPException(
                status_code=403,
                detail=ErrorDetail(
                    code="FORBIDDEN",
                    message="Staff account has no linked employee",
                ).model_dump(),
            )
        from halo.infrastructure.orm import EmployeeOutlet as _EORM

        result = await session.execute(
            select(_EORM.outlet_id).where(_EORM.employee_id == current_user.employee_id)
        )
        staff_outlet_ids = {row[0] for row in result.all()}
        if outlet_id not in staff_outlet_ids:
            raise HTTPException(
                status_code=403,
                detail=ErrorDetail(
                    code="FORBIDDEN",
                    message="You do not have access to this outlet",
                ).model_dump(),
            )

    from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM

    outlet_emp_result = await session.execute(
        select(EmployeeOutletORM.employee_id).where(EmployeeOutletORM.outlet_id == outlet_id)
    )
    outlet_employee_ids = list(outlet_emp_result.scalars().all())

    emp_filter = outlet_employee_ids
    if employee_id:
        if employee_id not in outlet_employee_ids:
            raise HTTPException(
                status_code=400,
                detail=ErrorDetail(
                    code="BAD_REQUEST",
                    message="Employee is not assigned to this outlet",
                ).model_dump(),
            )
        emp_filter = [employee_id]

    if current_user.role == "staff" and current_user.employee_id:
        emp_filter = [eid for eid in emp_filter if eid == current_user.employee_id]
        if not emp_filter:
            return []

    if not emp_filter:
        return []

    appointments = await appointment_svc.list(
        start_date,
        end_date,
        employee_id=emp_filter[0] if len(emp_filter) == 1 else None,
        outlet_id=outlet_id,
    )
    if len(emp_filter) > 1:
        appointments = [a for a in appointments if a.employee_id in emp_filter]

    from halo.api.models.appointments import AppointmentListOut, AppointmentOut
    from halo.domain.employees.dao import EmployeeDAO
    from halo.domain.customers.dao import CustomerDAO

    emp_dao = EmployeeDAO(session)
    cust_dao = CustomerDAO(session)

    items = []
    for a in appointments:
        emp = await emp_dao.get_by_id(a.employee_id) if a.employee_id else None
        cust = await cust_dao.get_by_id(a.customer_id) if a.customer_id else None
        items.append(
            AppointmentOut.from_domain(
                appointment=a,
                employee_name=emp.name if emp else None,
                customer_name=cust.name if cust else None,
                customer_email=cust.email if cust else None,
                customer_phone=cust.phone if cust else None,
            )
        )

    return AppointmentListOut(appointments=items, total=len(items))


@router.get("/{outlet_id}/services")
async def list_outlet_services(
    outlet_id: str,
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_staff),
) -> list[OutletServiceOut]:
    await _verify_outlet_access(outlet_id, current_user)
    from halo.infrastructure.orm import OutletService as OutletServiceORM

    # Each outlet has its own explicit outlet_services rows (seeded on creation).
    # Join directly — no fallback needed.
    result = await session.execute(
        select(
            ServiceORM.id,
            ServiceORM.name,
            ServiceORM.description,
            ServiceORM.duration_minutes,
            OutletServiceORM.is_active,
        )
        .join(
            OutletServiceORM,
            (OutletServiceORM.outlet_id == outlet_id)
            & (OutletServiceORM.service_id == ServiceORM.id),
        )
        .where(ServiceORM.is_active.is_(True))
        .order_by(ServiceORM.name)
    )
    return [
        OutletServiceOut(
            id=row[0],
            name=row[1],
            description=row[2],
            duration_minutes=row[3],
            outlet_is_active=row[4],
        )
        for row in result.all()
    ]


@router.patch(
    "/{outlet_id}/services/{service_id}",
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def toggle_outlet_service(
    outlet_id: str,
    service_id: str,
    body: dict,
    session: AsyncSession = Depends(get_db),
) -> OutletServiceOut:
    svc = await session.get(ServiceORM, service_id)
    if svc is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Service {service_id} not found"
            ).model_dump(),
        )
    if not svc.is_active:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(
                code="CONFLICT",
                message="Cannot activate a globally inactive service",
            ).model_dump(),
        )

    is_active = body.get("is_active", True)
    dao = OutletServiceDAO(session)
    await dao.upsert(outlet_id, service_id, is_active)

    return OutletServiceOut(
        id=svc.id,
        name=svc.name,
        description=svc.description,
        duration_minutes=svc.duration_minutes,
        outlet_is_active=is_active,
    )
