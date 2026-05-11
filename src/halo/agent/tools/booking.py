from __future__ import annotations

from datetime import datetime

from pydantic_ai import RunContext

from halo.agent._error import _friendly_error
from halo.deps import BookingDeps
from halo.exceptions import ConflictError, NotFoundError


async def _outlet_label(ctx: RunContext[BookingDeps]) -> str:
    if ctx.deps.outlet_id is None:
        return ""
    from halo.domain.outlets.service import OutletService

    svc = OutletService(session=ctx.deps.session)
    try:
        outlet = await svc.get(ctx.deps.outlet_id)
        return f" at **{outlet.name}**"
    except NotFoundError:
        return ""


def _fmt_dt(dt: datetime) -> str:
    h = dt.hour
    m = dt.minute
    if h == 0:
        t = "12am"
    elif h < 12:
        t = f"{h}am"
    elif h == 12:
        t = "12pm"
    else:
        t = f"{h - 12}pm"
    if m:
        t = f"{t[:-2]}.{m:02d}{t[-2:]}"
    day = dt.strftime("%d %b").lstrip("0")
    return f"{day} {t}"


async def find_available_employees(
    ctx: RunContext[BookingDeps],
    service_id: str,
    date: str,
) -> str:
    """Find employees capable of delivering a service on a given date,
    with their free slots.

    Args:
        service_id: The ID of the service
        date: The date to check in ISO format (e.g., "2026-04-28")
    """
    tz = ctx.deps.timezone
    target_date = datetime.fromisoformat(date).replace(tzinfo=tz)

    try:
        results = await ctx.deps.smart_booking.find_available_employees(service_id, target_date)
    except (NotFoundError, Exception) as e:
        return _friendly_error(e)

    if not results:
        d = target_date.strftime("%A, %B %d, %Y")
        return f"No employees are available for that service on {d}."

    d = target_date.strftime("%d %b %Y").lstrip("0")
    lines = [f"Available employees for {d}:"]
    internal: list[str] = [f"service_id: {service_id}"]
    for ea in results:
        slot_strs = ", ".join(
            f"{s.start.strftime('%H:%M')}–{s.end.strftime('%H:%M')}" for s in ea.slots
        )
        lines.append(f"  • {ea.employee.name}: {slot_strs}")
        internal.append(f"employee_id: {ea.employee.id}")
    if internal:
        lines.append("")
        lines.append("[INTERNAL DATA]")
        lines.extend(internal)
    return "\n".join(lines)


async def smart_book(
    ctx: RunContext[BookingDeps],
    service_id: str,
    employee_id: str,
    customer_email: str,
    customer_name: str,
    start_time: str,
    customer_phone: str | None = None,
) -> str:
    """Book an appointment for a customer with a specific employee and service.

    Args:
        service_id: The ID of the service to book
        employee_id: The ID of the employee to assign
        customer_email: Customer's email address (used for deduplication)
        customer_name: Customer's full name
        start_time: Start time in ISO 8601 format
        customer_phone: Optional customer phone number
    """
    dry_run = ctx.deps.dry_run
    start = datetime.fromisoformat(start_time)

    try:
        result = await ctx.deps.smart_booking.book(
            service_id=service_id,
            employee_id=employee_id,
            customer_email=customer_email,
            customer_name=customer_name,
            customer_phone=customer_phone,
            start_time=start,
            outlet_id=ctx.deps.outlet_id,
            pending_confirmation=ctx.deps.pending_confirmation,
            dry_run=dry_run,
        )
    except ConflictError as e:
        return f"Cannot book: {e.message}"
    except Exception as e:
        return _friendly_error(e)

    prefix = "DRY RUN — no changes were made. " if dry_run else ""
    outlet = await _outlet_label(ctx)
    return (
        f"{prefix}✅ Appointment **{result.title}** reserved{outlet}: "
        f"**{_fmt_dt(result.start_time)}** to **{_fmt_dt(result.end_time)}**.\n\n"
        "Your slot is held — once the booking is confirmed, you'll receive a notification."
    )


async def smart_book_any(
    ctx: RunContext[BookingDeps],
    service_id: str,
    customer_email: str,
    customer_name: str,
    start_time: str,
    customer_phone: str | None = None,
) -> str:
    """Book an appointment with any available employee for a given service and time.

    Use this when the customer does not have a preference for a specific employee.
    The system will iterate through all capable employees and pick the first one
    that has a free slot covering the requested time.

    Args:
        service_id: The ID of the service to book
        customer_email: Customer's email address (used for deduplication)
        customer_name: Customer's full name
        start_time: Start time in ISO 8601 format
        customer_phone: Optional customer phone number
    """
    dry_run = ctx.deps.dry_run
    start = datetime.fromisoformat(start_time)

    try:
        result = await ctx.deps.smart_booking.book_any(
            service_id=service_id,
            customer_email=customer_email,
            customer_name=customer_name,
            start_time=start,
            customer_phone=customer_phone,
            outlet_id=ctx.deps.outlet_id,
            pending_confirmation=ctx.deps.pending_confirmation,
            dry_run=dry_run,
        )
    except ConflictError as e:
        return f"Cannot book: {e.message}"
    except Exception as e:
        return _friendly_error(e)

    prefix = "DRY RUN — no changes were made. " if dry_run else ""
    outlet = await _outlet_label(ctx)
    return (
        f"{prefix}✅ Appointment **{result.title}** reserved{outlet}: "
        f"**{_fmt_dt(result.start_time)}** to **{_fmt_dt(result.end_time)}**.\n\n"
        "Your slot is held — once the booking is confirmed, you'll receive a notification."
    )


async def create_appointment(
    ctx: RunContext[BookingDeps],
    title: str,
    start_time: str,
    end_time: str,
    description: str | None = None,
) -> str:
    """Create a generic appointment without employee/service assignment.

    Args:
        title: Title/name of the appointment
        start_time: Start time in ISO 8601 format
        end_time: End time in ISO 8601 format
        description: Optional description
    """
    start = datetime.fromisoformat(start_time)
    end = datetime.fromisoformat(end_time)
    dry_run = ctx.deps.dry_run

    try:
        result = await ctx.deps.booking.create(
            title,
            start,
            end,
            description,
            outlet_id=ctx.deps.outlet_id,
            pending_confirmation=ctx.deps.pending_confirmation,
            dry_run=dry_run,
        )
    except ConflictError as e:
        return f"Cannot book: {e.message}"
    except Exception as e:
        return _friendly_error(e)

    prefix = "DRY RUN — no changes were made. " if dry_run else ""
    outlet = await _outlet_label(ctx)
    return (
        f"{prefix}✅ Appointment **{result.title}** reserved{outlet}: "
        f"**{_fmt_dt(result.start_time)}** to **{_fmt_dt(result.end_time)}**.\n\n"
        "Your slot is held — once the booking is confirmed, you'll receive a notification."
    )


async def cancel_appointment(ctx: RunContext[BookingDeps], appointment_id: str) -> str:
    """Cancel an existing appointment by its ID.

    Args:
        appointment_id: The unique ID of the appointment to cancel
    """
    dry_run = ctx.deps.dry_run

    try:
        result = await ctx.deps.booking.cancel(appointment_id, dry_run=dry_run)
    except Exception as e:
        return _friendly_error(e)

    prefix = "DRY RUN — no changes were made. " if dry_run else ""
    return (
        f"{prefix}Appointment **{result.title}** "
        f"{'would be ' if dry_run else ''}cancelled: "
        f"{_fmt_dt(result.start_time)} to {_fmt_dt(result.end_time)}"
    )


async def list_appointments(ctx: RunContext[BookingDeps], start_date: str, end_date: str) -> str:
    """List appointments within a date range.

    Args:
        start_date: Start of date range in ISO format
        end_date: End of date range in ISO format
    """
    tz = ctx.deps.timezone
    start = datetime.fromisoformat(start_date).replace(tzinfo=tz)
    end = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59, tzinfo=tz)

    appointments = await ctx.deps.booking.list(start, end)

    if not appointments:
        return f"No appointments found between {start_date} and {end_date}."

    lines = [f"Appointments ({start_date} to {end_date}):"]
    internal: list[str] = []
    for appt in appointments:
        lines.append(
            f"  • [{appt.status.value.upper()}] {appt.title} — "
            f"{_fmt_dt(appt.start_time)} to {_fmt_dt(appt.end_time)}"
        )
        internal.append(f"appointment_id: {appt.id}")
    if internal:
        lines.append("")
        lines.append("[INTERNAL DATA]")
        lines.extend(internal)
    return "\n".join(lines)
