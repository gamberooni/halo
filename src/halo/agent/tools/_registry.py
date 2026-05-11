from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic_ai import Agent

from halo.agent.tools.availability import (
    check_availability,
    get_availability_rules,
)
from halo.agent.tools.booking import (
    cancel_appointment,
    create_appointment,
    find_available_employees,
    list_appointments,
    smart_book,
    smart_book_any,
)
from halo.agent.tools.chat import escalate_to_human, list_outlets, set_outlet
from halo.agent.tools.customers import search_customers
from halo.agent.tools.employees import create_employee, list_employees
from halo.agent.tools.services import (
    create_service,
    list_services,
    search_service,
)
from halo.deps import BookingDeps

TOOL_GROUPS: dict[str, list[Callable[..., Any]]] = {
    "availability": [check_availability, get_availability_rules],
    "booking": [
        find_available_employees,
        smart_book,
        smart_book_any,
        create_appointment,
        cancel_appointment,
        list_appointments,
    ],
    "employees": [create_employee, list_employees],
    "services": [create_service, list_services, search_service],
    "chat": [escalate_to_human, list_outlets, set_outlet],
    "customers": [search_customers],
}


def register_tools(
    agent: Agent[BookingDeps, str],
    include: set[str] | None = None,
    exclude: set[str] | None = None,
) -> None:
    groups = set(TOOL_GROUPS.keys())
    selected = include if include is not None else groups
    selected = selected - (exclude or set())

    for group_name in sorted(selected):
        for tool_fn in TOOL_GROUPS.get(group_name, []):
            agent.tool(tool_fn)
