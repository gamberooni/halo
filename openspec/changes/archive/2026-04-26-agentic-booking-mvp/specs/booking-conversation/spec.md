## ADDED Requirements

### Requirement: Tool functions use @agent.tool decorator with type hints
The system SHALL register tool functions using Pydantic AI's `@agent.tool` decorator. Parameter types and docstrings SHALL define the tool schema automatically (no manual JSON schema). Each tool function SHALL accept a `RunContext[BookingDeps]` as its first parameter for dependency injection.

#### Scenario: Tool schema auto-generated from function signature
- **WHEN** a tool function `check_availability(ctx: RunContext[BookingDeps], date: str, duration_minutes: int = 60)` is decorated with `@agent.tool`
- **THEN** the LLM receives a properly formatted tool schema with `date` (required string) and `duration_minutes` (optional integer, default 60)

### Requirement: System prompt instructs agent as booking assistant
The system SHALL define an `instructions` parameter on the Pydantic AI Agent that establishes the agent's role, available actions, date/time format expectations (ISO 8601), timezone awareness, and guidance on asking clarifying questions before acting.

#### Scenario: System prompt guides agent behavior
- **WHEN** a new conversation session starts
- **THEN** the instructions are included with the first agent run, establishing the agent's persona and constraints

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
