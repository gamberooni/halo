## MODIFIED Requirements

### Requirement: Message history is convertible to pydantic-ai format
The system SHALL expose a helper `messages_to_pydantic_ai(messages: list[Message]) -> list[ModelMessage]` in `booking_agent.domain.chat.service` that converts stored `Message` records into the `pydantic_ai.messages.ModelMessage` format required by `agent.run(message_history=...)`. Only `customer` and `assistant` role messages are included; `staff` messages are excluded from the agent history to avoid confusing the agent about prior human responses.

The resulting list SHALL produce structurally valid pydantic-ai message sequences. Each customer message SHALL be represented as a `ModelRequest` with a `UserPromptPart`. Each assistant message SHALL be represented as a `ModelResponse` with a `TextPart`. The sequence SHALL always alternate (request, response, request, response), with no consecutive messages of the same type. If the stored history violates this invariant (e.g. two consecutive assistant messages), the helper SHALL skip the violating messages to preserve a valid sequence.

#### Scenario: Customer-assistant pairs convert correctly
- **WHEN** the DB contains three turns (customer, assistant, customer, assistant, customer)
- **THEN** `messages_to_pydantic_ai` returns a valid pydantic-ai history alternating `ModelRequest`/`ModelResponse`

#### Scenario: Staff messages excluded from agent history
- **WHEN** a staff message exists in the conversation history between two customer messages
- **THEN** the staff message does not appear in the converted pydantic-ai history

#### Scenario: Incomplete final turn is included
- **WHEN** the last stored message is a customer message with no assistant response yet
- **THEN** the customer message is included in the history so the agent processes it as the current turn

## ADDED Requirements

### Requirement: CLI REPL opens a new DB session per turn
The CLI REPL (`_run_repl`) SHALL open a new `async with db.session()` context for each user input turn rather than sharing a single session across the entire REPL lifetime. Each turn's session is committed or rolled back independently, preventing stale identity-map state and ensuring that a tool exception in one turn does not corrupt the session for subsequent turns.

#### Scenario: Session closed after each turn
- **WHEN** the user sends a message and the agent responds
- **THEN** the DB session opened for that turn is closed before the next prompt is displayed

#### Scenario: Exception in one turn does not crash REPL
- **WHEN** a tool raises an unhandled exception during a REPL turn
- **THEN** the session for that turn is rolled back, an error message is displayed, and the REPL continues accepting further input

#### Scenario: Long REPL session remains functional
- **WHEN** a user conducts 20 consecutive turns in a single REPL session
- **THEN** each turn uses a fresh session and the REPL remains responsive throughout
