from __future__ import annotations


from fastapi import APIRouter, Depends

from sqlalchemy.ext.asyncio import AsyncSession

from halo.api.deps import (
    get_db,
    get_employee_service,
    get_leave_service,
    require_admin,
    require_outlet_admin_or_admin,
)
from halo.api.models.employees import (
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
)
from halo.api.models.leaves import LeaveCreate, LeaveOut
from halo.domain.employees.dao import EmployeeDAO
from halo.domain.employees.service import EmployeeService
from halo.domain.leaves.models import LeaveType
from halo.domain.leaves.service import EmployeeLeaveService
from halo.domain.outlets.dao import OutletDAO
from halo.exceptions import ForbiddenError, NotFoundError

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_employees(
    include_inactive: bool = False,
    outlet_id: str | None = None,
    service: EmployeeService = Depends(get_employee_service),
) -> list[EmployeeOut]:
    employees = await service.list(include_inactive=include_inactive)
    if not employees:
        return []
    emp_ids = [emp.id for emp in employees]
    dao = EmployeeDAO(service.session)
    svc_map = await dao.list_services_for_employees(emp_ids)
    outlet_map = await dao.list_outlets_for_employees(emp_ids)
    results = []
    for emp in employees:
        emp.outlet_ids = outlet_map.get(emp.id, [])
        if outlet_id and outlet_id not in emp.outlet_ids:
            continue
        results.append(
            EmployeeOut.from_domain(emp, service_ids=svc_map.get(emp.id, []), linked=emp.linked)
        )
    return results


@router.post("", status_code=201, dependencies=[Depends(require_outlet_admin_or_admin)])
async def create_employee(
    body: EmployeeCreate,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    employee = await service.create(name=body.name, email=body.email, phone=body.phone)

    if current_user.role != "admin" and current_user.outlet_ids:
        from halo.domain.employees.dao import EmployeeDAO as _EmpDAO

        dao = _EmpDAO(session)
        for oid in current_user.outlet_ids:
            await dao.assign_outlet(employee.id, oid)

    return EmployeeOut.from_domain(employee)


@router.get("/{employee_id}", dependencies=[Depends(require_outlet_admin_or_admin)])
async def get_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeOut:
    employee = await service.get(employee_id)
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
    employee = await service.update(employee_id, name=body.name, email=body.email, phone=body.phone)
    return EmployeeOut.from_domain(employee)


@router.delete("/{employee_id}", dependencies=[Depends(require_outlet_admin_or_admin)])
async def deactivate_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    await service.deactivate(employee_id)
    employee = await service.get(employee_id)
    return EmployeeOut.from_domain(employee)


@router.post("/{employee_id}/reactivate", dependencies=[Depends(require_outlet_admin_or_admin)])
async def reactivate_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
    session: AsyncSession = Depends(get_db),
    current_user=Depends(require_outlet_admin_or_admin),
) -> EmployeeOut:
    await _verify_employee_outlet_access(employee_id, session, current_user)
    await service.reactivate(employee_id)
    employee = await service.get(employee_id)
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
    await service.assign_service(employee_id, service_id)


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
    emp_outlet_ids = set(await OutletDAO(session).list_outlet_ids_for_employee(employee_id))
    if not emp_outlet_ids.intersection(set(current_user.outlet_ids)):
        raise ForbiddenError("You do not have access to this employee")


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
    leave = await leave_service.add_leave(
        employee_id=employee_id,
        from_date=body.from_date,
        to_date=body.to_date,
        leave_type=LeaveType(body.leave_type),
        notes=body.notes,
    )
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
        raise NotFoundError(f"Leave {leave_id} not found")
