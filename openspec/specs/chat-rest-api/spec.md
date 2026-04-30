## MODIFIED Requirements

### Requirement: REST endpoint for synchronous chat message processing
The system SHALL expose `POST /chat/message` accepting `{conversation_id: str, content: str, platform: str}`. It SHALL perform the same agent invocation and persistence logic as the WebSocket handler and return `{message_id: str, content: str, role: "assistant"}` in the response body. No streaming — the full response is returned when the agent completes.

Before invoking the agent, the handler SHALL run `check_input(body.content, settings.guardrails)`. If `GuardResult.blocked` is `True`, the handler SHALL return the `REDIRECT_MESSAGE` constant as the assistant reply without storing the customer message or invoking the agent.

After the agent produces a reply, the handler SHALL apply `scrub_output(reply_text, settings.guardrails)` to the response before persisting it and returning it to the caller.

If the agent response begins with `ESCALATE_TO_HUMAN:`, the endpoint SHALL trigger the same escalation handling as the WebSocket handler: update conversation status to `pending_human`, run the summarisation agent, emit an SSE notification, and return a customer-friendly holding message instead of the raw sentinel string.

#### Scenario: Valid message returns agent response
- **WHEN** `POST /chat/message` is called with a valid `conversation_id` and content
- **THEN** HTTP 200 is returned with the assistant's response in the body

#### Scenario: Unknown conversation returns 404
- **WHEN** `POST /chat/message` is called with an unknown `conversation_id`
- **THEN** HTTP 404 is returned

#### Scenario: Escalation sentinel triggers escalation flow
- **WHEN** the agent returns a response starting with `ESCALATE_TO_HUMAN:` via the REST endpoint
- **THEN** the conversation status is updated to `pending_human`, the summarisation agent is invoked, an SSE notification is emitted, and the response body contains a customer-friendly holding message (not the raw sentinel)

#### Scenario: Escalation sentinel never returned raw to client
- **WHEN** the agent escalates via the REST path
- **THEN** the HTTP response body contains no `ESCALATE_TO_HUMAN:` string

#### Scenario: Injection-pattern message returns redirect without agent call
- **WHEN** `POST /chat/message` is called with content matching a prompt-injection pattern
- **THEN** HTTP 200 is returned with the `REDIRECT_MESSAGE` body; the agent is NOT invoked

#### Scenario: PII in agent reply is scrubbed before response body is returned
- **WHEN** the agent's reply contains an email or phone number
- **THEN** the HTTP response body and the stored assistant message both contain `[REDACTED]` in place of the PII

### Requirement: REST endpoint for creating or resuming a conversation
The system SHALL expose `POST /chat/conversations` accepting `{email: str, name: str, platform: str, platform_conversation_id: str | None}`. It SHALL call `CustomerService.get_or_create()` and `ChatService.get_or_create_conversation()` and return `{conversation_id: str, customer_id: str}`.

#### Scenario: New customer and conversation created
- **WHEN** `POST /chat/conversations` is called with an unknown email
- **THEN** a new `Customer` and new `Conversation` are created and their IDs returned

#### Scenario: Returning customer resumes on social platform
- **WHEN** `POST /chat/conversations` is called with `platform="whatsapp"` and a known `platform_conversation_id`
- **THEN** the existing conversation is returned, no duplicates created

### Requirement: REST endpoint for listing conversation history
The system SHALL expose `GET /chat/conversations/{conversation_id}/messages` returning `list[MessageOut]` ordered chronologically. This endpoint is used by social media webhook handlers to sync message history and by the admin dashboard chat history view.

#### Scenario: Returns messages in order
- **WHEN** a conversation has 5 messages and this endpoint is called
- **THEN** all 5 messages are returned ordered oldest-first
