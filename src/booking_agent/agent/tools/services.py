from __future__ import annotations

from pydantic_ai import RunContext

from booking_agent.agent._error import _friendly_error
from booking_agent.deps import BookingDeps


async def create_service(
    ctx: RunContext[BookingDeps],
    name: str,
    duration_minutes: int,
    description: str | None = None,
) -> str:
    """Create a new service/product offering.

    Args:
        name: Service name
        duration_minutes: Default duration in minutes (must be > 0)
        description: Optional description
    """
    from booking_agent.domain.services.service import ServiceService

    svc = ServiceService(session=ctx.deps.session)
    try:
        service = await svc.create(
            name=name, description=description, duration_minutes=duration_minutes
        )
    except ValueError as e:
        return _friendly_error(e)
    return (
        f"Service created: {service.name} "
        f"({service.duration_minutes} min)\n\n"
        f"[INTERNAL DATA]\nservice_id: {service.id}"
    )


async def list_services(ctx: RunContext[BookingDeps]) -> str:
    """List all services in the catalog."""
    from booking_agent.domain.services.service import ServiceService

    svc = ServiceService(session=ctx.deps.session)
    services = await svc.list()
    if not services:
        return "No services configured."
    lines = ["Services:"]
    internal: list[str] = []
    for s in services:
        desc = f" — {s.description}" if s.description else ""
        lines.append(f"  • {s.name} ({s.duration_minutes} min{desc})")
        internal.append(f"service_id: {s.id}")
    if internal:
        lines.append("")
        lines.append("[INTERNAL DATA]")
        lines.extend(internal)
    return "\n".join(lines)


async def search_service(ctx: RunContext[BookingDeps], name: str) -> str:
    """Search for services by name (fuzzy match).

    Use this when a customer mentions a service by an informal or partial name.

    Args:
        name: The service name (or partial name) to search for
    """
    from booking_agent.domain.services.service import ServiceService

    svc = ServiceService(session=ctx.deps.session)
    services = await svc.search_by_name(name)
    if not services:
        return f"No active services matching '{name}' were found."

    lines = [f"Services matching '{name}':"]
    internal: list[str] = []
    for s in services:
        desc = f" — {s.description}" if s.description else ""
        lines.append(f"  • {s.name} ({s.duration_minutes} min{desc})")
        internal.append(f"service_id: {s.id}")
    if internal:
        lines.append("")
        lines.append("[INTERNAL DATA]")
        lines.extend(internal)
    return "\n".join(lines)
