from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from booking_agent.api.deps import (
    get_availability_service,
    require_outlet_admin_or_admin,
)
from booking_agent.api.models.availability import (
    AvailabilityRuleCreate,
    AvailabilityRuleOut,
    CalendarBlockOut,
    OverrideCreate,
    OverrideOut,
    ScheduleCreate,
    ScheduleOut,
    SlotOut,
)
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.domain.availability.service import AvailabilityService

router = APIRouter(tags=["availability"])


@router.get("/availability", dependencies=[Depends(require_outlet_admin_or_admin)])
async def check_availability(
    date: datetime = Query(..., description="Date to check (ISO 8601)"),
    service: AvailabilityService = Depends(get_availability_service),
) -> list[SlotOut]:
    slots = await service.check_slots(date)
    return [SlotOut.from_domain(s) for s in slots]


@router.get("/availability/rules", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_availability_rules(
    service: AvailabilityService = Depends(get_availability_service),
) -> list[AvailabilityRuleOut]:
    rules = await service.list_rules()
    return [AvailabilityRuleOut.from_domain(r) for r in rules]


@router.post(
    "/availability/rules",
    status_code=201,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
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
    dependencies=[Depends(require_outlet_admin_or_admin)],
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


@router.post(
    "/availability/schedules",
    status_code=201,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def create_schedule(
    body: ScheduleCreate,
    service: AvailabilityService = Depends(get_availability_service),
) -> ScheduleOut:
    try:
        schedule = await service.add_schedule(
            body.employee_id,
            body.date,
            body.start_time,
            body.end_time,
            service_ids=body.service_ids,
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return ScheduleOut.from_domain(schedule)


@router.get("/availability/schedules", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_schedules(
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    employee_id: str | None = Query(None),
    service: AvailabilityService = Depends(get_availability_service),
) -> list[ScheduleOut]:
    schedules = await service.list_schedules(from_date, to_date, employee_id=employee_id)
    return [ScheduleOut.from_domain(s) for s in schedules]


@router.delete(
    "/availability/schedules/{schedule_id}",
    status_code=204,
    dependencies=[Depends(require_outlet_admin_or_admin)],
    responses={404: {"model": ErrorDetail}},
)
async def delete_schedule(
    schedule_id: str,
    service: AvailabilityService = Depends(get_availability_service),
) -> None:
    deleted = await service.delete_schedule(schedule_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Schedule {schedule_id} not found"
            ).model_dump(),
        )


@router.post(
    "/availability/overrides",
    status_code=201,
    dependencies=[Depends(require_outlet_admin_or_admin)],
)
async def create_override(
    body: OverrideCreate,
    service: AvailabilityService = Depends(get_availability_service),
) -> OverrideOut:
    try:
        override = await service.add_override(
            body.employee_id,
            body.date,
            is_day_off=body.is_day_off,
            start_time=body.start_time,
            end_time=body.end_time,
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=ErrorDetail(code="CONFLICT", message=str(e)).model_dump(),
        ) from e
    return OverrideOut.from_domain(override)


@router.get("/availability/overrides", dependencies=[Depends(require_outlet_admin_or_admin)])
async def list_overrides(
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    employee_id: str | None = Query(None),
    service: AvailabilityService = Depends(get_availability_service),
) -> list[OverrideOut]:
    overrides = await service.list_overrides(from_date, to_date, employee_id=employee_id)
    return [OverrideOut.from_domain(o) for o in overrides]


@router.delete(
    "/availability/overrides/{override_id}",
    status_code=204,
    dependencies=[Depends(require_outlet_admin_or_admin)],
    responses={404: {"model": ErrorDetail}},
)
async def delete_override(
    override_id: str,
    service: AvailabilityService = Depends(get_availability_service),
) -> None:
    deleted = await service.delete_override(override_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                code="NOT_FOUND", message=f"Override {override_id} not found"
            ).model_dump(),
        )


@router.get("/availability/calendar", dependencies=[Depends(require_outlet_admin_or_admin)])
async def get_calendar(
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    employee_id: str | None = Query(None),
    outlet_id: str | None = Query(None),
    service: AvailabilityService = Depends(get_availability_service),
) -> list[CalendarBlockOut]:
    if to_date < from_date:
        raise HTTPException(
            status_code=422,
            detail=ErrorDetail(
                code="VALIDATION_ERROR", message="to_date must be on or after from_date"
            ).model_dump(),
        )
    delta = (to_date - from_date).days
    if delta > 42:
        raise HTTPException(
            status_code=422,
            detail=ErrorDetail(
                code="VALIDATION_ERROR", message="Calendar range must not exceed 42 days"
            ).model_dump(),
        )
    blocks = await service.list_calendar_blocks(
        from_date, to_date, employee_id=employee_id, outlet_id=outlet_id
    )
    return [CalendarBlockOut.from_domain(b) for b in blocks]
