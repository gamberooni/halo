from __future__ import annotations

from pydantic_ai import RunContext

from halo.agent._error import _friendly_error
from halo.deps import BookingDeps
from halo.domain.customers.service import CustomerService
from halo.domain.customers.suggestions import MergeSuggestion
from halo.domain.customers.suggestion_store import SuggestionStore


async def search_customers(ctx: RunContext[BookingDeps], query: str) -> str:
    """Search for customers by name, email, or phone.

    Use this to look up customers when a user mentions their name, email, or phone.
    If multiple results are returned, ask the user to disambiguate.

    Args:
        query: Name, email, or phone to search for
    """
    service = CustomerService(session=ctx.deps.session)

    results: dict[str, tuple | None] = {}

    by_name = await service._dao.search_by_name(query)
    for c in by_name:
        results.setdefault(c.id, (c, "name"))

    by_phone = await service._dao.search_by_phone(query)
    for c in by_phone:
        results.setdefault(c.id, (c, "phone"))

    by_email = await service._dao.get_by_email(query)
    if by_email is not None:
        results.setdefault(by_email.id, (by_email, "email"))

    if not results:
        return f"No customers found matching '{query}'."

    customers = [v[0] for v in results.values()]

    if len(customers) == 1:
        c = customers[0]
        phone_display = c.phone or "N/A"
        lines = [
            f"Found customer: {c.name} ({c.email})",
            f"Phone: {phone_display}",
            "",
            "[DATA]",
            f"id: {c.id}",
        ]
        return "\n".join(lines)

    lines = [f"Found {len(customers)} customers matching '{query}':"]
    internal: list[str] = []
    for c in customers:
        phone_display = c.phone or "N/A"
        lines.append(f"  • {c.name} — {c.email} — phone: {phone_display}")
        internal.append(f"id: {c.id}")
    if internal:
        lines.append("")
        lines.append("[DATA]")
        lines.extend(internal)
    return "\n".join(lines)


async def flag_duplicate(ctx: RunContext[BookingDeps], primary_id: str, suspected_id: str) -> str:
    """Flag two customers as suspected duplicates for admin review.

    Use this when a customer indicates they may have another account
    (e.g., "I think I used my work email last time"). This does NOT
    merge the accounts — it only creates a suggestion for admin review.

    Args:
        primary_id: UUID of the primary customer
        suspected_id: UUID of the suspected duplicate customer
    """
    try:
        service = CustomerService(session=ctx.deps.session)
        primary = await service._dao.get_by_id(primary_id)
        suspected = await service._dao.get_by_id(suspected_id)
        if primary is None:
            return f"No customer found with ID {primary_id}"
        if suspected is None:
            return f"No customer found with ID {suspected_id}"

        suggestion = MergeSuggestion.new(
            customer_id=primary_id,
            suspected_customer_id=suspected_id,
            source="agent-conversation",
        )
        SuggestionStore.add(suggestion)
        return (
            f"I've flagged {primary.name} ({primary.email}) and "
            f"{suspected.name} ({suspected.email}) as possible duplicates. "
            f"An admin will review and merge them if appropriate."
        )
    except Exception as e:
        return _friendly_error(e)
