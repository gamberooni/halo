from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from booking_agent.api.deps import (
    get_outlet_service,
    get_closure_service,
    require_admin,
)
from booking_agent.api.models.closures import ClosureCreate, ClosureOut
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.api.models.outlets import OutletCreate, OutletOut, OutletUpdate
from booking_agent.domain.closures.models import ClosureType
from booking_agent.domain.closures.service import BusinessClosureService
from booking_agent.domain.outlets.service import OutletService

router = APIRouter(prefix="/outlets", tags=["outlets"], dependencies=[Depends(require_admin)])


@router.post("", status_code=201)
async def create_outlet(
    body: OutletCreate,
    service: OutletService = Depends(get_outlet_service),
) -> OutletOut:
    try:
        outlet = await service.create(name=body.name, address=body.address)
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return OutletOut.from_domain(outlet)


@router.get("")
async def list_outlets(
    include_inactive: bool = False,
    service: OutletService = Depends(get_outlet_service),
) -> list[OutletOut]:
    outlets = await service.list_all(include_inactive=include_inactive)
    return [OutletOut.from_domain(o) for o in outlets]


@router.get("/{outlet_id}")
async def get_outlet(
    outlet_id: str,
    service: OutletService = Depends(get_outlet_service),
) -> OutletOut:
    try:
        outlet = await service.get(outlet_id)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return OutletOut.from_domain(outlet)


@router.patch("/{outlet_id}")
async def update_outlet(
    outlet_id: str,
    body: OutletUpdate,
    service: OutletService = Depends(get_outlet_service),
) -> OutletOut:
    try:
        outlet = await service.update(
            outlet_id, name=body.name, address=body.address, is_active=body.is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return OutletOut.from_domain(outlet)


@router.post("/{outlet_id}/employees/{employee_id}", status_code=204)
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


@router.delete("/{outlet_id}/employees/{employee_id}", status_code=204)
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


@router.get("/{outlet_id}/employees")
async def list_outlet_employees(
    outlet_id: str,
    service: OutletService = Depends(get_outlet_service),
) -> list[str]:
    return await service.list_employee_ids(outlet_id)


@router.post("/{outlet_id}/closures", status_code=201)
async def create_closure(
    outlet_id: str,
    body: ClosureCreate,
    closure_service: BusinessClosureService = Depends(get_closure_service),
) -> ClosureOut:
    try:
        closure = await closure_service.add_closure(
            outlet_id=outlet_id,
            date=body.date,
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


@router.get("/{outlet_id}/closures")
async def list_closures(
    outlet_id: str,
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    closure_service: BusinessClosureService = Depends(get_closure_service),
) -> list[ClosureOut]:
    closures = await closure_service.list_by_range(outlet_id, from_date, to_date)
    return [ClosureOut.from_domain(c) for c in closures]


@router.delete("/{outlet_id}/closures/{closure_id}", status_code=204)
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
