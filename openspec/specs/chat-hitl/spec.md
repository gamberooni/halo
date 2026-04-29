## ADDED Requirements

### Requirement: HandoverSummary is a structured Pydantic model
The system SHALL define a `HandoverSummary` Pydantic `BaseModel` in `booking_agent.domain.chat.models` with fields:
- `service_requested: str | None` — the service the customer was enquiring about
- `bottleneck: str` — concise description of why the agent could not resolve the request
- `current_ask: str` — what the customer wants right now, in plain language
- `full_summary_text: str` — 2–4 sentence narrative summary of the conversation

#### Scenario: Deserialise stored summary
- **WHEN** `HandoverSummary.model_validate_json(conversation.handover_summary)` is called on a conversation with a stored summary
- **THEN** all four fields are populated correctly

### Requirement: Summarisation agent generates HandoverSummary via a dedicated LLM call
The system SHALL define a `create_summarisation_agent() -> Agent[None, HandoverSummary]` factory in `booking_agent.agent`. This agent SHALL use the same LLM model as the booking agent but with a focused system prompt instructing it to analyse a conversation transcript and return a structured `HandoverSummary`. It SHALL have `result_type=HandoverSummary` so pydantic-ai validates and parses the output automatically. The summarisation agent is stateless — it receives no `deps_type`.

`app.state.summarisation_agent` SHALL hold the constructed instance, created once in `create_app()` lifespan.

#### Scenario: Summary generated from conversation history
- **WHEN** `await summarisation_agent.run(conversation_transcript)` is called with a multi-turn booking conversation
- **THEN** a `HandoverSummary` with non-empty `bottleneck` and `current_ask` fields is returned

### Requirement: Agent tool escalates conversation to human with auto-generated summary
The system SHALL register an `escalate_to_human(ctx, reason: str) -> str` tool on the booking agent. When called, the tool SHALL:
1. Load the conversation history via `ChatService.get_history()`
2. Format the history as a readable transcript string
3. Run `app.state.summarisation_agent.run(transcript)` to produce a `HandoverSummary`
4. Call `ChatService.set_handover_summary(conversation_id, summary.model_dump_json())`
5. Call `ChatService.update_status(conversation_id, ConversationStatus.PENDING_HUMAN)`
6. Broadcast an SSE escalation event to all connected staff members
7. Return the holding message text: "I'm connecting you with a member of our team. They'll be with you shortly."

The agent's system prompt SHALL instruct it to call `escalate_to_human` when:
- The customer explicitly requests a human ("speak to someone", "talk to a person", etc.)
- The request is outside booking scope (complaints, refunds, medical questions)
- The agent has failed to resolve the same issue after two attempts

#### Scenario: Customer requests human
- **WHEN** the customer sends "I'd like to speak to a real person"
- **THEN** `escalate_to_human` is called, the conversation status becomes `pending_human`, a `HandoverSummary` is stored, and the customer receives a holding message

#### Scenario: Agent cannot resolve after two attempts
- **WHEN** the agent has attempted the same booking action twice and failed
- **THEN** the agent calls `escalate_to_human` with an appropriate reason

### Requirement: SSE endpoint broadcasts escalation events to authenticated staff
The system SHALL expose `GET /admin/notifications` (JWT-protected) as a Server-Sent Events endpoint. Each connected staff client receives:
- `event: escalation` — when a conversation transitions to `pending_human`; data includes `{ conversation_id, customer_name, summary: HandoverSummary }`
- `event: resolved` — when a conversation is resolved; data includes `{ conversation_id }`
- `event: ping` — every 30 seconds to keep the connection alive

The server SHALL maintain an in-memory set of active SSE response queues (one per connected staff client). Events are broadcast to all queues. On client disconnect, the queue is removed.

#### Scenario: Staff notified on escalation
- **WHEN** a customer conversation is escalated and two staff members are connected to `/admin/notifications`
- **THEN** both receive the `escalation` SSE event with the conversation summary

#### Scenario: No connected staff — event not lost
- **WHEN** no staff members are connected and an escalation occurs
- **THEN** the event is not buffered (acceptable — staff will see the conversation in the queue on next load)

### Requirement: Staff can claim and reply to escalated conversations
The system SHALL expose `POST /chat/staff-message` (JWT-protected) accepting `{ conversation_id: str, content: str }`. It SHALL:
1. Verify the conversation exists and has `status` in (`pending_human`, `human_active`)
2. Set `status = human_active` if not already
3. Persist the message with `role: staff`
4. Deliver the message text to the customer's active WebSocket connection (if connected)
5. Return the persisted `Message`

#### Scenario: Staff reply delivered to customer
- **WHEN** a staff member sends a message and the customer's WebSocket is open
- **THEN** the customer sees the message appear in the thread

#### Scenario: Staff reply when customer is offline
- **WHEN** a staff member sends a message and no WebSocket is open for the conversation
- **THEN** the message is persisted; the customer will see it when they reconnect

### Requirement: Staff can return the conversation to the agent
The system SHALL expose `POST /chat/conversations/{conversation_id}/return-to-agent` (JWT-protected). It SHALL:
1. Set `status = active`
2. Persist a system message with `role: assistant` and content: "You're back with our booking assistant. How can I help?"
3. Return the updated `Conversation`

#### Scenario: Handback resumes agent handling
- **WHEN** `return-to-agent` is called and the customer sends a subsequent message
- **THEN** the WebSocket handler detects `status=active` and runs the booking agent as normal

### Requirement: WebSocket connection registry for staff-to-customer message delivery
The system SHALL maintain an in-memory mapping `{ conversation_id: WebSocket }` on `app.state.active_connections`. The WebSocket handler SHALL register the connection on accept and deregister on disconnect. `POST /chat/staff-message` SHALL look up the connection in this registry to deliver the message in real time.

#### Scenario: Connection registered on accept
- **WHEN** a customer connects to `/ws/chat/{conversation_id}`
- **THEN** the connection is added to `app.state.active_connections[conversation_id]`

#### Scenario: Connection deregistered on disconnect
- **WHEN** the customer's WebSocket closes
- **THEN** `app.state.active_connections` no longer contains the entry
