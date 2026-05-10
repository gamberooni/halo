from __future__ import annotations

from pydantic_ai import RunContext

from halo.deps import BookingDeps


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


async def list_outlets(ctx: RunContext[BookingDeps]) -> str:
    """List all active branches/outlets.

    Use this to show the customer which branches are available when they
    haven't specified a preference or when you need to ask which branch
    they want to visit.

    Returns a numbered list of outlets with their names and addresses.
    """
    from halo.domain.outlets.service import OutletService

    svc = OutletService(session=ctx.deps.session)
    outlets = await svc.list_all()

    if not outlets:
        return "No branches are currently available."

    lines = ["Here are our branches:\n"]
    for i, outlet in enumerate(outlets, 1):
        parts = [f"{i}. **{outlet.name}**"]
        if outlet.address:
            parts.append(f" — {outlet.address}")
        lines.append("".join(parts))

    lines.append("\nWhich branch would you like to visit?")

    internal = "\n\n[INTERNAL DATA]\n"
    for outlet in outlets:
        internal += f"outlet_id={outlet.id} name={outlet.name}\n"

    return "\n".join(lines) + internal


async def set_outlet(
    ctx: RunContext[BookingDeps],
    outlet_id: str,
) -> str:
    """Route the current conversation to a specific branch/outlet.

    Call this after the customer chooses a branch. This updates the
    conversation so that future bookings are associated with the
    selected outlet.

    Args:
        outlet_id: The ID of the outlet to route to (from list_outlets)
    """
    from halo.domain.chat.service import ChatService
    from halo.domain.outlets.service import OutletService

    if ctx.deps.conversation_id is None:
        return "Unable to set branch — no active conversation."

    outlet_svc = OutletService(session=ctx.deps.session)
    try:
        outlet = await outlet_svc.get(outlet_id)
    except ValueError:
        return f"Branch not found (id={outlet_id}). Please choose from the available branches."

    chat_svc = ChatService(session=ctx.deps.session)
    await chat_svc.set_outlet(ctx.deps.conversation_id, outlet_id)

    ctx.deps.outlet_id = outlet_id

    return f"Great! You're now chatting with **{outlet.name}**. How can I help you today?"
