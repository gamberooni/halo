## MODIFIED Requirements

### Requirement: WebSocket endpoint accepts customer chat messages
The system SHALL expose a WebSocket endpoint at `/ws/chat/{conversation_id}`. On connection, the endpoint SHALL validate that `conversation_id` exists in the DB. If not found, it SHALL reject the HTTP upgrade with a 403 or close immediately after accept with code 4004. The endpoint SHALL NOT call `websocket.close()` before `websocket.accept()`.

#### Scenario: Valid conversation connects successfully
- **WHEN** a client connects to `/ws/chat/{valid_id}`
- **THEN** the WebSocket connection is accepted

#### Scenario: Invalid conversation rejected
- **WHEN** a client connects to `/ws/chat/nonexistent`
- **THEN** the WebSocket is accepted then immediately closed with code 4004, delivering the reason string to the client

### Requirement: Inbound messages trigger the booking agent and stream a response
For each text message received on the WebSocket, the handler SHALL:
1. Enforce a maximum message length (configurable, default 4096 bytes); messages exceeding the limit SHALL be rejected with an error frame without invoking the agent
2. Increment a per-connection rate-limit counter; if more than a configurable number of agent calls occur within a rolling window, the excess messages SHALL be rejected with a rate-limit error frame
3. Run `check_input(data, settings.guardrails)`; if `GuardResult.blocked` is `True`, send `{"type": "delta", "content": REDIRECT_MESSAGE}` followed by `{"type": "done"}` and `continue` without persisting the message or invoking the agent
4. Persist the message as `role=customer` via `ChatService`
5. Load full conversation history via `ChatService.get_history()`
6. Convert history to pydantic-ai format via `messages_to_pydantic_ai()`
7. Run the shared `app.state.agent` using `run_stream()` with `BookingDeps` constructed from the current session
8. Stream incremental response tokens as `{"type": "delta", "content": "<chunk>"}` frames
9. Apply `scrub_output(reply_text, settings.guardrails)` to the fully-assembled response before persistence and delivery
10. Persist the scrubbed agent response as `role=assistant`
11. Send `{"type": "done"}` to signal completion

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

#### Scenario: Injection-pattern message receives redirect without agent call
- **WHEN** a customer sends a message matching a prompt-injection pattern
- **THEN** the client receives the generic redirect message as a delta frame and the agent is NOT invoked

#### Scenario: PII in agent reply is scrubbed before delivery
- **WHEN** the agent's reply contains an email or phone number
- **THEN** the stored message and the delta frames sent to the client both contain `[REDACTED]` in place of the PII

### Requirement: Shared agent instance is used for all WebSocket sessions
The system SHALL retrieve the booking agent from `request.app.state.agent` — a single instance constructed in `create_app()` lifespan. Each WebSocket request constructs its own `BookingDeps` with a fresh DB session. Service objects (`AppointmentService`, `AvailabilityService`, `SmartBookingService`) SHALL be constructed once per connection, outside the per-message loop.

#### Scenario: Multiple concurrent sessions use the same agent
- **WHEN** two customers are chatting simultaneously
- **THEN** both use the same `Agent` object but have independent `BookingDeps` and message histories

#### Scenario: Service objects constructed once per connection
- **WHEN** a customer sends 10 messages in one WebSocket session
- **THEN** `AppointmentService`, `AvailabilityService`, and `SmartBookingService` are each instantiated exactly once for that connection

### Requirement: WebSocket endpoint registers connection in active_connections registry
On accept, the WebSocket handler SHALL register the connection by writing directly to `app.state.active_connections[conversation_id]`. The handler SHALL NOT use `getattr` with a default dict fallback, as this creates a throwaway object that is not stored on `app.state`. On disconnect (normal or error), it SHALL remove the entry.

#### Scenario: Connection registered on accept
- **WHEN** a customer connects to `/ws/chat/{conversation_id}`
- **THEN** `app.state.active_connections[conversation_id]` holds the WebSocket and staff messages can be pushed to the client

#### Scenario: Connection deregistered on disconnect
- **WHEN** the customer's WebSocket closes
- **THEN** `conversation_id` is removed from `app.state.active_connections`

#### Scenario: Staff push delivered to connected client
- **WHEN** a staff member sends a message via `POST /chat/staff-message` while the customer is connected
- **THEN** the message is delivered via the WebSocket to the customer in real time

### Requirement: Inbound messages are gated by conversation status
Before processing any inbound message, the handler SHALL load the current conversation and check its `status`:

- `active` → proceed with agent invocation (existing behaviour)
- `pending_human` → persist the customer message to the DB, then send holding message: "You're in the queue — a staff member will be with you shortly." Do NOT invoke the agent.
- `human_active` → persist the customer message to the DB; send informational message: "You're connected with a staff member." Do NOT invoke the agent.
- `resolved` → send message: "This conversation has been closed." Close the WebSocket with code 4000.

#### Scenario: Message received on pending_human conversation is persisted
- **WHEN** a customer sends a message while `status=pending_human`
- **THEN** the message is stored in the DB and the customer receives the holding message; the agent is NOT invoked

#### Scenario: Message received on human_active conversation is persisted
- **WHEN** a customer sends a message while `status=human_active`
- **THEN** the message is persisted and the customer is informed a staff member is handling it; the agent is NOT invoked

### Requirement: WebSocket handler is resilient to agent errors
If the agent raises an exception during tool execution or streaming, the handler SHALL catch it, send `{"type": "error", "content": "Sorry, something went wrong. Please try again."}` followed by `{"type": "done"}`, and keep the WebSocket connection open.

#### Scenario: Tool error does not disconnect the customer
- **WHEN** the booking agent raises an exception internally
- **THEN** the WebSocket connection remains open and the customer receives an error frame followed by a done frame
