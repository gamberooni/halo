## MODIFIED Requirements

### Requirement: Inbound messages trigger the booking agent and stream a response
For each text message received on the WebSocket, the handler SHALL:
1. Enforce a maximum message length (configurable, default 4096 bytes); messages exceeding the limit SHALL be rejected with an error frame without invoking the agent
2. Increment a per-connection rate-limit counter; if more than a configurable number of agent calls occur within a rolling window, the excess messages SHALL be rejected with a rate-limit error frame
3. Persist the message as `role=customer` via `ChatService`
4. Load full conversation history via `ChatService.get_history()`
5. Convert history to pydantic-ai format via `messages_to_pydantic_ai()`
6. Determine which agent to use: if `conversation.test_prompt_id` is set, use the ephemeral test agent constructed at connection open; otherwise use the shared `app.state.agent`
7. Stream incremental response tokens as `{"type": "delta", "content": "<chunk>"}` frames
8. Persist the fully-assembled agent response as `role=assistant`
9. Send `{"type": "done"}` to signal completion

#### Scenario: Full round-trip with streaming
- **WHEN** a customer sends "What's available for a Classic Facial on Friday?"
- **THEN** the client receives multiple delta frames followed by a done frame containing the agent's availability response

#### Scenario: Message persisted before and after agent run
- **WHEN** a message is sent and the agent responds
- **THEN** both the customer message and the fully-assembled assistant response are stored in the `messages` table

#### Scenario: Oversized message rejected without agent call
- **WHEN** a client sends a message exceeding the max length
- **THEN** an error frame is returned and no LLM call is made

#### Scenario: Rate-limited message rejected
- **WHEN** a client sends messages faster than the configured rate limit allows
- **THEN** excess messages receive a rate-limit error frame and no LLM call is made

#### Scenario: Test conversation uses ephemeral agent
- **WHEN** the conversation has a non-null `test_prompt_id` and a customer sends a message
- **THEN** the handler uses the ephemeral agent built from the draft prompt at connection open, not `app.state.agent`

### Requirement: Shared agent instance is used for all standard WebSocket sessions
The system SHALL retrieve the booking agent from `request.app.state.agent` — a single instance constructed in `create_app()` lifespan — for all conversations where `test_prompt_id` is NULL. Each WebSocket request constructs its own `BookingDeps` with a fresh DB session. Service objects (`AppointmentService`, `AvailabilityService`, `SmartBookingService`) SHALL be constructed once per connection, outside the per-message loop.

For conversations where `test_prompt_id` is NOT NULL, the handler SHALL construct an ephemeral agent once at connection open using `await create_agent(...)` with the draft prompt content loaded from `prompt_templates`. This ephemeral agent SHALL be stored in a local variable and SHALL NOT be written to `app.state`.

#### Scenario: Multiple concurrent sessions use the same agent
- **WHEN** two customers are chatting simultaneously on standard (non-test) conversations
- **THEN** both use the same `Agent` object from `app.state` but have independent `BookingDeps` and message histories

#### Scenario: Ephemeral test agent is not stored on app.state
- **WHEN** an admin opens a test conversation WebSocket
- **THEN** the draft agent is constructed and held in a local variable only; `app.state.agent` is not modified

#### Scenario: Service objects constructed once per connection
- **WHEN** a customer sends 10 messages in one WebSocket session
- **THEN** `AppointmentService`, `AvailabilityService`, and `SmartBookingService` are each instantiated exactly once for that connection
