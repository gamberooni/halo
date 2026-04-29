from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from booking_agent.api.deps import get_smart_booking_service, require_staff
from booking_agent.api.models.errors import ErrorDetail
from booking_agent.api.models.smart_booking import EmployeeAvailabilityOut
from booking_agent.domain.smart_booking.service import SmartBookingService

router = APIRouter(
    prefix="/bookings", tags=["smart-booking"], dependencies=[Depends(require_staff)]
)


@router.get("/available")
async def find_available_employees(
    service_id: str = Query(..., description="Service ID to check availability for"),
    date: datetime = Query(..., description="Date to check (ISO 8601)"),
    service: SmartBookingService = Depends(get_smart_booking_service),
) -> list[EmployeeAvailabilityOut]:
    try:
        results = await service.find_available_employees(service_id, date)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(code="NOT_FOUND", message=str(e)).model_dump(),
        ) from e
    return [EmployeeAvailabilityOut.from_domain(r) for r in results]
