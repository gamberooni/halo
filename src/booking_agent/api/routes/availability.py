from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from booking_agent.api.deps import get_availability_service, require_admin
from booking_agent.api.models.availability import (
    AvailabilityRuleCreate,
    AvailabilityRuleOut,
    SlotOut,
)
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.domain.availability.service import AvailabilityService

router = APIRouter(tags=["availability"], dependencies=[Depends(require_admin)])


@router.get("/availability")
async def check_availability(
    date: datetime = Query(..., description="Date to check (ISO 8601)"),
    service: AvailabilityService = Depends(get_availability_service),
) -> list[SlotOut]:
    slots = await service.check_slots(date)
    return [SlotOut.from_domain(s) for s in slots]


@router.get("/availability/rules")
async def list_availability_rules(
    service: AvailabilityService = Depends(get_availability_service),
) -> list[AvailabilityRuleOut]:
    rules = await service.list_rules()
    return [AvailabilityRuleOut.from_domain(r) for r in rules]


@router.post("/availability/rules", status_code=201)
async def create_availability_rule(
    body: AvailabilityRuleCreate,
    service: AvailabilityService = Depends(get_availability_service),
) -> AvailabilityRuleOut:
    try:
        rule = await service.add_rule(
            body.day_of_week,
            body.start_time,
            body.end_time,
            employee_id=body.employee_id,
            service_ids=body.service_ids,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return AvailabilityRuleOut.from_domain(rule)


@router.delete(
    "/availability/rules/{rule_id}",
    status_code=204,
    responses={404: {"model": ErrorDetail}},
)
async def delete_availability_rule(
    rule_id: str,
    service: AvailabilityService = Depends(get_availability_service),
) -> None:
    deleted = await service.delete_rule(rule_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Availability rule {rule_id} not found"
            ).model_dump(),
        )
