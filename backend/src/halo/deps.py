from __future__ import annotations

from dataclasses import dataclass, field
from datetime import tzinfo
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.appointments.service import AppointmentService
from halo.domain.availability.service import AvailabilityService
from halo.domain.smart_booking.service import SmartBookingService


@dataclass
class BookingDeps:
    """Dependencies injected into agent booking tools for a single conversation turn."""

    booking: AppointmentService
    availability: AvailabilityService
    smart_booking: SmartBookingService
    session: AsyncSession
    dry_run: bool = False
    timezone: tzinfo = field(default_factory=lambda: ZoneInfo("Asia/Kuala_Lumpur"))
    outlet_id: str | None = None
    conversation_id: str | None = None
    pending_confirmation: bool = True
