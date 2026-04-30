from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from booking_agent.api.deps import get_leave_service, require_admin
from booking_agent.api.models.leaves import LeaveOut
from booking_agent.domain.leaves.service import EmployeeLeaveService

router = APIRouter(prefix="/leave", tags=["leave"], dependencies=[Depends(require_admin)])


@router.get("")
async def list_leave(
    from_date: date = Query(..., alias="from"),
    to_date: date = Query(..., alias="to"),
    employee_id: str | None = Query(None),
    service: EmployeeLeaveService = Depends(get_leave_service),
) -> list[LeaveOut]:
    leaves = await service.list_by_range(from_date, to_date, employee_id=employee_id)
    return [LeaveOut.from_domain(lv) for lv in leaves]
