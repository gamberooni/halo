## MODIFIED Requirements

### Requirement: Tool functions use @agent.tool decorator with type hints
The system SHALL register tool functions using Pydantic AI's `@agent.tool` decorator. Parameter types and docstrings SHALL define the tool schema automatically (no manual JSON schema). Each tool function SHALL accept a `RunContext[BookingDeps]` as its first parameter for dependency injection. Optional parameters SHALL use `str | None` union syntax rather than `Optional[str]`.

#### Scenario: Tool schema auto-generated from function signature
- **WHEN** a tool function `check_availability(ctx: RunContext[BookingDeps], date: str, duration_minutes: int = 60)` is decorated with `@agent.tool`
- **THEN** the LLM receives a properly formatted tool schema with `date` (required string) and `duration_minutes` (optional integer, default 60)

### Requirement: System prompt instructs agent as booking assistant
The system SHALL define an `instructions` parameter on the Pydantic AI Agent that establishes the agent's role, available actions, date/time format expectations (ISO 8601), timezone awareness, and guidance on asking clarifying questions before acting. The instructions SHALL be constructed at `create_agent()` time with shop name, current date, and timezone interpolated.

#### Scenario: System prompt guides agent behavior
- **WHEN** a new conversation session starts
- **THEN** the instructions are included with the first agent run, establishing the agent's persona and constraints including the shop name and current date

### Requirement: System resolves relative date and time expressions
The system SHALL provide a utility that converts common natural language date/time expressions into concrete datetime objects, using the current date as reference. Supported expressions SHALL include: "today", "tomorrow", "next Monday" through "next Sunday", and time expressions like "3pm", "14:00", "noon". The LLM is instructed to resolve these in its tool call arguments.

#### Scenario: Resolve "tomorrow at 3pm"
- **WHEN** the current date is 2026-04-25 and the expression is "tomorrow at 3pm"
- **THEN** the utility returns 2026-04-26T15:00:00 in the configured timezone

#### Scenario: Resolve "next Tuesday"
- **WHEN** the current date is 2026-04-25 (Saturday) and the expression is "next Tuesday"
- **THEN** the utility returns 2026-04-28 (the following Tuesday)

### Requirement: Agent asks for missing information before acting
The system prompt SHALL instruct the agent to ask clarifying questions when required information is missing from a user's request rather than making assumptions.

#### Scenario: Booking request without time
- **WHEN** user says "I need a meeting with John next Friday"
- **THEN** the agent asks what time they'd like to schedule, and optionally for how long

#### Scenario: Booking request with all details
- **WHEN** user says "book a dentist appointment tomorrow at 2pm for 1 hour"
- **THEN** the agent proceeds to check availability and book without asking further questions

## ADDED Requirements

### Requirement: Tool error messages do not expose raw UUIDs
Tool functions that catch `ValueError` from domain services SHALL NOT pass the raw exception message directly to the LLM when it contains a UUID. Instead, they SHALL map the error to a customer-friendly message (e.g. "That service could not be found." instead of "Service a3f9c1b2-... not found").

#### Scenario: Service not found error is friendly
- **WHEN** `_find_available_employees` is called with an invalid service ID and the domain raises a ValueError
- **THEN** the tool returns "That service could not be found. Please try searching by name." rather than the raw error string with UUID

#### Scenario: Employee-service mismatch error is friendly
- **WHEN** `_smart_book` is called and the employee is not assigned to the service
- **THEN** the tool returns a human-readable explanation without exposing employee or service UUIDs

### Requirement: Employee availability check treats no scheduled rules as unavailable
`AvailabilityService.check_slots()` SHALL return an empty list when an `employee_id` is provided and the employee has no availability rules for the requested day. The system SHALL NOT fall back to global rules for employee-specific queries. Global rules apply only when `employee_id` is `None`.

#### Scenario: Unscheduled employee shows as unavailable
- **WHEN** an employee has availability rules only for Monday/Wednesday/Friday and `check_slots()` is called for a Tuesday
- **THEN** an empty list is returned (not the global rule slots for Tuesday)

#### Scenario: Global rules still apply for general availability check
- **WHEN** `check_slots()` is called with `employee_id=None` for a Tuesday
- **THEN** global availability rules for Tuesday are used as before
