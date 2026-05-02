from __future__ import annotations


from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.api.deps import (
    get_db,
    get_employee_service,
    get_leave_service,
    require_admin,
    require_outlet_admin_or_admin,
)
from booking_agent.api.models.employees import (
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
)
from booking_agent.api.models.leaves import LeaveCreate, LeaveOut
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.service import EmployeeService
from booking_agent.domain.leaves.models import LeaveType
from booking_agent.domain.leaves.service import EmployeeLeaveService

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_employees(
    include_inactive: bool = False,
    outlet_id: str | None = None,
    service: EmployeeService = Depends(get_employee_service),
) -> list[EmployeeOut]:
    employees = await service.list(include_inactive=include_inactive)
    results = []
    for emp in employees:
        dao = EmployeeDAO(service.session)
        service_ids = await dao.list_services(emp.id)
        emp.outlet_ids = await dao.list_outlets(emp.id)
        if outlet_id and outlet_id not in emp.outlet_ids:
            continue
        results.append(EmployeeOut.from_domain(emp, service_ids=service_ids, linked=emp.linked))
    return results


@router.post("", status_code=201, dependencies=[Depends(require_outlet_admin_or_admin)])
async def create_employee(
    body: EmployeeCreate,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    try:
        employee = await service.create(name=body.name, email=body.email, phone=body.phone)
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e

    if current_user.role != "admin" and current_user.outlet_ids:
        from booking_agent.domain.employees.dao import EmployeeDAO as _EmpDAO

        dao = _EmpDAO(session)
        for oid in current_user.outlet_ids:
            await dao.assign_outlet(employee.id, oid)

    return EmployeeOut.from_domain(employee)


@router.get("/{employee_id}", dependencies=[Depends(require_outlet_admin_or_admin)])
async def get_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeOut:
    try:
        employee = await service.get(employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    dao = EmployeeDAO(service.session)
    service_ids = await dao.list_services(employee_id)
    return EmployeeOut.from_domain(employee, service_ids=service_ids, linked=employee.linked)


@router.patch("/{employee_id}", dependencies=[Depends(require_outlet_admin_or_admin)])
async def update_employee(
    employee_id: str,
    body: EmployeeUpdate,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    try:
        employee = await service.update(
            employee_id, name=body.name, email=body.email, phone=body.phone
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return EmployeeOut.from_domain(employee)


@router.delete("/{employee_id}", dependencies=[Depends(require_outlet_admin_or_admin)])
async def deactivate_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    try:
        await service.deactivate(employee_id)
        employee = await service.get(employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return EmployeeOut.from_domain(employee)


@router.post("/{employee_id}/reactivate", dependencies=[Depends(require_outlet_admin_or_admin)])
async def reactivate_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    try:
        await service.reactivate(employee_id)
        employee = await service.get(employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return EmployeeOut.from_domain(employee)


@router.post(
    "/{employee_id}/services/{service_id}",
    status_code=204,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def assign_service(
    employee_id: str,
    service_id: str,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> None:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    try:
        await service.assign_service(employee_id, service_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e


@router.delete(
    "/{employee_id}/services/{service_id}",
    status_code=204,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def unassign_service(
    employee_id: str,
    service_id: str,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> None:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    await service.unassign_service(employee_id, service_id)


@router.post(
    "/{employee_id}/outlets/{outlet_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
async def assign_outlet(
    employee_id: str,
    outlet_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> None:
    dao = EmployeeDAO(service.session)
    await dao.assign_outlet(employee_id, outlet_id)


@router.delete(
    "/{employee_id}/outlets/{outlet_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
async def unassign_outlet(
    employee_id: str,
    outlet_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> None:
    dao = EmployeeDAO(service.session)
    await dao.unassign_outlet(employee_id, outlet_id)


async def _verify_employee_outlet_access(
    employee_id: str, session: AsyncSession, current_user
) -> None:
    if current_user.role == "admin":
        return
    from booking_agent.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM

    result = await session.execute(
        select(EmployeeOutletORM.outlet_id).where(EmployeeOutletORM.employee_id == employee_id)
    )
    emp_outlet_ids = set(result.scalars().all())
    if not emp_outlet_ids.intersection(set(current_user.outlet_ids)):
        raise HTTPException(
            status_code=403,
            detail=ErrorDetail(
                code="FORBIDDEN",
                message="You do not have access to this employee",
            ).model_dump(),
        )


@router.post(
    "/{employee_id}/leave",
    status_code=201,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def create_leave(
    employee_id: str,
    body: LeaveCreate,
    leave_service: EmployeeLeaveService = Depends(get_leave_service),
) -> LeaveOut:
    try:
        leave = await leave_service.add_leave(
            employee_id=employee_id,
            from_date=body.from_date,
            to_date=body.to_date,
            leave_type=LeaveType(body.leave_type),
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return LeaveOut.from_domain(leave)


@router.get("/{employee_id}/leave", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_employee_leave(
    employee_id: str,
    leave_service: EmployeeLeaveService = Depends(get_leave_service),
) -> list[LeaveOut]:
    leaves = await leave_service.list_by_employee(employee_id)
    return [LeaveOut.from_domain(lv) for lv in leaves]


@router.delete(
    "/{employee_id}/leave/{leave_id}",
    status_code=204,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def delete_employee_leave(
    employee_id: str,
    leave_id: str,
    leave_service: EmployeeLeaveService = Depends(get_leave_service),
) -> None:
    deleted = await leave_service.delete(leave_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Leave {leave_id} not found"
            ).model_dump(),
        )
