from __future__ import annotations

from datetime import datetime

from pydantic_ai import RunContext

from booking_agent.deps import BookingDeps


async def check_availability(ctx: RunContext[BookingDeps], date: str) -> str:
    """Check available time slots for a given date.

    Args:
        date: The date to check in ISO format (e.g., "2026-04-28")
    """
    tz = ctx.deps.timezone
    target_date = datetime.fromisoformat(date).replace(tzinfo=tz)
    slots = await ctx.deps.availability.check_slots(target_date)

    if not slots:
        return (
            f"No availability configured for {target_date.strftime('%A, %B %d, %Y')}."
        )

    lines = [f"Available slots for {target_date.strftime('%A, %B %d, %Y')}:"]
    for slot in slots:
        lines.append(f"  {slot.start.strftime('%H:%M')} – {slot.end.strftime('%H:%M')}")
    return "\n".join(lines)


async def get_availability_rules(ctx: RunContext[BookingDeps]) -> str:
    """Get the current availability rules that define when bookings are allowed."""
    rules = await ctx.deps.availability.list_rules()

    if not rules:
        return "No availability rules configured."

    day_names = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    lines = ["Current availability rules:"]
    for rule in rules:
        lines.append(
            f"  • {day_names[rule.day_of_week]}: {rule.start_time} – {rule.end_time}"
        )
    return "\n".join(lines)
