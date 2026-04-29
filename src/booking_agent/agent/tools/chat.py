from __future__ import annotations

from pydantic_ai import RunContext

from booking_agent.deps import BookingDeps


async def escalate_to_human(
    ctx: RunContext[BookingDeps],
    reason: str,
) -> str:
    """Escalate the current conversation to a human staff member.

    Use this when a customer explicitly asks to speak with a human, or when you
    cannot resolve their request after multiple attempts.

    Args:
        reason: Why the conversation needs human intervention
    """
    return "ESCALATE_TO_HUMAN:" + reason
