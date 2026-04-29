## ADDED Requirements

### Requirement: Agent is configured using Pydantic AI Agent class
The system SHALL define a Pydantic AI `Agent` instance with: model provider, system instructions, a `deps_type` of `BookingDeps`, and tool functions registered via `@agent.tool`. The agent handles the agentic loop (reasoning, tool calling, response generation) automatically.

#### Scenario: Agent configuration at startup
- **WHEN** the application starts
- **THEN** a Pydantic AI Agent is created with the configured model, booking-specific instructions, and all tool functions registered

### Requirement: Agent maintains conversation context within a session
The system SHALL pass message history from the previous agent run's result into the next run via the `message_history` parameter, enabling multi-turn conversations where the agent can reference prior turns.

#### Scenario: Follow-up message references earlier context
- **WHEN** user first asks "what's available on Friday?" and then asks "book the 10am slot"
- **THEN** the agent understands "the 10am slot" refers to the Friday availability shown in the previous response and books accordingly

### Requirement: Agent produces final text response after each turn
After processing a user message (including any tool calls), the system SHALL return a human-readable text response via `result.output`.

#### Scenario: Tool call succeeds
- **WHEN** the agent successfully creates an appointment via a tool call
- **THEN** the agent returns a confirmation message summarizing the booked appointment details

#### Scenario: Tool call fails
- **WHEN** a tool call returns an error (e.g., time slot conflict)
- **THEN** the agent returns a message explaining the issue and suggests alternatives

### Requirement: Tool arguments are validated via Pydantic
Tool function parameters SHALL use Python type hints. Pydantic AI SHALL validate arguments automatically using Pydantic. If validation fails, the error is returned to the LLM for self-correction.

#### Scenario: Invalid argument type
- **WHEN** the LLM passes a non-date string where a datetime is expected
- **THEN** Pydantic validation rejects it and the LLM receives an error, prompting it to retry with correct data
