from __future__ import annotations

from pydantic_ai import RunContext

from booking_agent.agent._error import _friendly_error
from booking_agent.deps import BookingDeps


async def create_employee(
    ctx: RunContext[BookingDeps],
    name: str,
    email: str,
    phone: str | None = None,
) -> str:
    """Create a new employee/staff member.

    Args:
        name: Employee's full name
        email: Employee's email address (must be unique)
        phone: Optional phone number
    """
    from booking_agent.domain.employees.service import EmployeeService

    svc = EmployeeService(session=ctx.deps.session)
    try:
        employee = await svc.create(name=name, email=email, phone=phone)
    except ValueError as e:
        return _friendly_error(e)
    return (
        f"Employee created: {employee.name}\n\n"
        f"[INTERNAL DATA]\nemployee_id: {employee.id}"
    )


async def list_employees(ctx: RunContext[BookingDeps]) -> str:
    """List all employees."""
    from booking_agent.domain.employees.service import EmployeeService

    svc = EmployeeService(session=ctx.deps.session)
    employees = await svc.list()
    if not employees:
        return "No employees configured."
    lines = ["Employees:"]
    internal: list[str] = []
    for emp in employees:
        lines.append(f"  • {emp.name} ({emp.email})")
        internal.append(f"employee_id: {emp.id}")
    if internal:
        lines.append("")
        lines.append("[INTERNAL DATA]")
        lines.extend(internal)
    return "\n".join(lines)
