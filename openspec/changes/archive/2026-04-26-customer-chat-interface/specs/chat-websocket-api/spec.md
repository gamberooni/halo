## ADDED Requirements

### Requirement: WebSocket endpoint accepts customer chat messages
The system SHALL expose a WebSocket endpoint at `/ws/chat/{conversation_id}`. On connection, the endpoint SHALL validate that `conversation_id` exists in the DB. If not found, it SHALL close the connection with code 4004.

#### Scenario: Valid conversation connects successfully
- **WHEN** a client connects to `/ws/chat/{valid_id}`
- **THEN** the WebSocket connection is accepted

#### Scenario: Invalid conversation rejected
- **WHEN** a client connects to `/ws/chat/nonexistent`
- **THEN** the WebSocket is closed with code 4004

### Requirement: Inbound messages trigger the booking agent and stream a response
For each text message received on the WebSocket, the handler SHALL:
1. Persist the message as `role=customer` via `ChatService`
2. Load full conversation history via `ChatService.get_history()`
3. Convert history to pydantic-ai format via `messages_to_pydantic_ai()`
4. Run the shared `app.state.agent` with `BookingDeps` constructed from the current session
5. Persist the agent's response as `role=assistant`
6. Send the response text back to the WebSocket client

#### Scenario: Full round-trip
- **WHEN** a customer sends "What's available for a Classic Facial on Friday?"
- **THEN** the agent checks availability via its tools, and the WebSocket receives a text response listing available employees and time slots

#### Scenario: Message persisted before and after agent run
- **WHEN** a message is sent and the agent responds
- **THEN** both the customer message and assistant response are stored in the `messages` table

### Requirement: Shared agent instance is used for all WebSocket sessions
The system SHALL retrieve the booking agent from `request.app.state.agent` — a single instance constructed in `create_app()` lifespan. Each WebSocket request constructs its own `BookingDeps` with a fresh DB session.

#### Scenario: Multiple concurrent sessions use the same agent
- **WHEN** two customers are chatting simultaneously
- **THEN** both use the same `Agent` object but have independent `BookingDeps` and message histories

### Requirement: WebSocket endpoint registers connection in active_connections registry
On accept, the WebSocket handler SHALL register the connection in `app.state.active_connections[conversation_id]`. On disconnect (normal or error), it SHALL remove the entry. This registry is used by `POST /chat/staff-message` to deliver staff replies in real time.

#### Scenario: Connection registered on accept
- **WHEN** a customer connects to `/ws/chat/{conversation_id}`
- **THEN** `app.state.active_connections[conversation_id]` holds the WebSocket

#### Scenario: Connection deregistered on disconnect
- **WHEN** the customer's WebSocket closes
- **THEN** `conversation_id` is removed from `app.state.active_connections`

### Requirement: Inbound messages are gated by conversation status
Before processing any inbound message, the handler SHALL load the current conversation and check its `status`:

- `active` → proceed with agent invocation (existing behaviour)
- `pending_human` → send holding message: "You're in the queue — a staff member will be with you shortly." Do NOT invoke the agent.
- `human_active` → send informational message: "You're connected with a staff member." Do NOT invoke the agent.
- `resolved` → send message: "This conversation has been closed." Close the WebSocket with code 4000.

#### Scenario: Message received on pending_human conversation
- **WHEN** a customer sends a message while `status=pending_human`
- **THEN** they receive the holding message and the agent is NOT invoked

#### Scenario: Message received on human_active conversation
- **WHEN** a customer sends a message while `status=human_active`
- **THEN** the message is persisted and the customer is informed a staff member is handling it; the agent is NOT invoked

### Requirement: WebSocket handler is resilient to agent errors
If the agent raises an exception during tool execution, the handler SHALL catch it, send an error message to the client ("Sorry, something went wrong. Please try again."), and keep the WebSocket connection open.

#### Scenario: Tool error does not disconnect the customer
- **WHEN** the booking agent raises an exception internally
- **THEN** the WebSocket connection remains open and the customer receives an error message
