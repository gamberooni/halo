from __future__ import annotations


from fastapi import APIRouter, Depends, HTTPException

from booking_agent.api.deps import get_employee_service, get_leave_service, require_admin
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

router = APIRouter(prefix="/employees", tags=["employees"], dependencies=[Depends(require_admin)])


@router.get("")
async def list_employees(
    include_inactive: bool = False,
    service: EmployeeService = Depends(get_employee_service),
) -> list[EmployeeOut]:
    employees = await service.list(include_inactive=include_inactive)
    results = []
    for emp in employees:
        dao = EmployeeDAO(service.session)
        service_ids = await dao.list_services(emp.id)
        results.append(EmployeeOut.from_domain(emp, service_ids=service_ids, linked=emp.linked))
    return results


@router.post("", status_code=201)
async def create_employee(
    body: EmployeeCreate,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeOut:
    try:
        employee = await service.create(name=body.name, email=body.email, phone=body.phone)
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return EmployeeOut.from_domain(employee)


@router.get("/{employee_id}")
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


@router.patch("/{employee_id}")
async def update_employee(
    employee_id: str,
    body: EmployeeUpdate,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeOut:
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


@router.delete("/{employee_id}")
async def deactivate_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeOut:
    try:
        await service.deactivate(employee_id)
        employee = await service.get(employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return EmployeeOut.from_domain(employee)


@router.post("/{employee_id}/reactivate")
async def reactivate_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeOut:
    try:
        await service.reactivate(employee_id)
        employee = await service.get(employee_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return EmployeeOut.from_domain(employee)


@router.post("/{employee_id}/services/{service_id}", status_code=204)
async def assign_service(
    employee_id: str,
    service_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> None:
    try:
        await service.assign_service(employee_id, service_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e


@router.delete("/{employee_id}/services/{service_id}", status_code=204)
async def unassign_service(
    employee_id: str,
    service_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> None:
    await service.unassign_service(employee_id, service_id)


@router.post("/{employee_id}/leave", status_code=201)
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


@router.get("/{employee_id}/leave")
async def list_employee_leave(
    employee_id: str,
    leave_service: EmployeeLeaveService = Depends(get_leave_service),
) -> list[LeaveOut]:
    leaves = await leave_service.list_by_employee(employee_id)
    return [LeaveOut.from_domain(lv) for lv in leaves]


@router.delete("/{employee_id}/leave/{leave_id}", status_code=204)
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
