## ADDED Requirements

### Requirement: Customer chat UI is a React entry point in the Vite project
The customer chat UI SHALL be the `chat.html` entry point in the Vite project. It SHALL be served by FastAPI at `/chat`. The page has no sidebar or navigation — it is a full-screen chat interface.

### Requirement: Email gate prompts customer identification on first load
On first load, the customer chat UI SHALL display an email + name form (Shadcn Card). On submit, it SHALL call `POST /chat/conversations` with `platform="web"`. On success, the conversation thread view is shown and the `conversation_id` is stored in `sessionStorage`.

#### Scenario: Returning customer in same browser session
- **WHEN** a customer refreshes the page and `sessionStorage` contains a `conversation_id`
- **THEN** the email gate is skipped and the conversation thread is shown directly

#### Scenario: New customer submits email
- **WHEN** the customer submits their name and email
- **THEN** `POST /chat/conversations` is called, a new conversation is created, and the chat thread renders

### Requirement: Conversation thread renders messages with role-based styling
The conversation thread SHALL render messages as chat bubbles. Customer messages SHALL be right-aligned with a coloured background. Assistant messages SHALL be left-aligned with a neutral background. A typing indicator (animated ellipsis) SHALL be shown while the agent is processing.

#### Scenario: Message bubbles
- **WHEN** a customer message and an assistant response exist in the conversation
- **THEN** the customer message renders right-aligned and the assistant response renders left-aligned

### Requirement: Customer sends messages via WebSocket
After the conversation is established, the chat UI SHALL open a WebSocket connection to `/ws/chat/{conversation_id}`. Submitting the chat input SHALL send the message over the WebSocket and immediately render it in the thread (optimistic update). The typing indicator is shown until the assistant's response arrives.

#### Scenario: Optimistic message render
- **WHEN** the customer hits send
- **THEN** the message appears immediately in the thread without waiting for the server

#### Scenario: Assistant response displayed
- **WHEN** the WebSocket receives a text message from the server
- **THEN** the typing indicator is replaced by the assistant's message bubble

### Requirement: Chat UI is mobile-responsive
The chat UI SHALL be fully functional on mobile viewports (320px and above). The input field SHALL be pinned to the bottom of the viewport. The message thread SHALL scroll independently above the input.

### Requirement: Customer chat UI has no authentication
The chat UI SHALL require no login. The `conversation_id` UUID is the only session identifier. No admin data is accessible through this interface.
