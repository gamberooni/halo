## ADDED Requirements

### Requirement: REST endpoint for synchronous chat message processing
The system SHALL expose `POST /chat/message` accepting `{conversation_id: str, content: str, platform: str}`. It SHALL perform the same agent invocation and persistence logic as the WebSocket handler and return `{message_id: str, content: str, role: "assistant"}` in the response body. No streaming — the full response is returned when the agent completes.

#### Scenario: Valid message returns agent response
- **WHEN** `POST /chat/message` is called with a valid `conversation_id` and content
- **THEN** HTTP 200 is returned with the assistant's response in the body

#### Scenario: Unknown conversation returns 404
- **WHEN** `POST /chat/message` is called with an unknown `conversation_id`
- **THEN** HTTP 404 is returned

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
