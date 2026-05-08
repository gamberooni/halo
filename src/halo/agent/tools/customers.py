from __future__ import annotations

from pydantic_ai import RunContext

from halo.deps import BookingDeps
from halo.domain.customers.service import CustomerService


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
