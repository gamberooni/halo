from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.api.deps import (
    get_db,
    get_service_service,
    require_admin,
    require_outlet_admin_or_admin,
)
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.api.models.services import (
    ServiceCreate,
    ServiceImpactAppointment,
    ServiceImpactEmployee,
    ServiceImpactOut,
    ServiceOut,
    ServiceUpdate,
)
from booking_agent.domain.appointments.dao import AppointmentDAO
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.services.service import ServiceService

router = APIRouter(
    prefix="/services",
    tags=["services"],
    dependencies=[Depends(require_outlet_admin_or_admin)],
)


@router.get("")
async def list_services(
    include_inactive: bool = False,
    service: ServiceService = Depends(get_service_service),
) -> list[ServiceOut]:
    services = await service.list(include_inactive=include_inactive)
    return [ServiceOut.from_domain(s) for s in services]


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
async def create_service(
    body: ServiceCreate,
    service: ServiceService = Depends(get_service_service),
    session: AsyncSession = Depends(get_db),
) -> ServiceOut:
    svc = await service.create(
        name=body.name,
        description=body.description,
        duration_minutes=body.duration_minutes,
    )
    # Add this new service to every existing outlet's service list (active by default)
    from booking_agent.domain.outlets.dao import OutletDAO
    from booking_agent.infrastructure.orm import OutletService as OutletServiceORM

    outlet_dao = OutletDAO(session)
    outlets = await outlet_dao.list_all(include_inactive=True)
    for outlet in outlets:
        session.add(
            OutletServiceORM(
                outlet_id=outlet.id,
                service_id=svc.id,
                is_active=True,
            )
        )
    await session.commit()
    return ServiceOut.from_domain(svc)


@router.get("/{service_id}/impact")
async def get_service_impact(
    service_id: str,
    session: AsyncSession = Depends(get_db),
    service: ServiceService = Depends(get_service_service),
) -> ServiceImpactOut:
    try:
        await service.get(service_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e

    emp_dao = EmployeeDAO(session=session)
    appt_dao = AppointmentDAO(session=session)

    employees = await emp_dao.list_capable_employees(service_id)
    appointments = await appt_dao.list_by_service_id(service_id, exclude_cancelled=True)

    return ServiceImpactOut(
        employees=[ServiceImpactEmployee(id=e.id, name=e.name) for e in employees],
        appointments=[
            ServiceImpactAppointment(
                id=a.id,
                title=a.title,
                start_time=a.start_time,
                status=a.status.value,
            )
            for a in appointments
        ],
    )


@router.get("/{service_id}")
async def get_service(
    service_id: str,
    service: ServiceService = Depends(get_service_service),
) -> ServiceOut:
    try:
        svc = await service.get(service_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return ServiceOut.from_domain(svc)


@router.patch("/{service_id}")
async def update_service(
    service_id: str,
    body: ServiceUpdate,
    service: ServiceService = Depends(get_service_service),
) -> ServiceOut:
    try:
        svc = await service.update(
            service_id,
            name=body.name,
            description=body.description,
            duration_minutes=body.duration_minutes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return ServiceOut.from_domain(svc)


@router.delete("/{service_id}", status_code=204)
async def deactivate_service(
    service_id: str,
    service: ServiceService = Depends(get_service_service),
) -> None:
    try:
        await service.deactivate(service_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e


@router.post("/{service_id}/reactivate", status_code=200)
async def reactivate_service(
    service_id: str,
    service: ServiceService = Depends(get_service_service),
) -> ServiceOut:
    try:
        await service.reactivate(service_id)
        svc = await service.get(service_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return ServiceOut.from_domain(svc)
