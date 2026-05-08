## MODIFIED Requirements

### Requirement: Customer chat UI is a React entry point in the Vite project
The customer chat UI SHALL be the `chat.html` entry point in the Vite project. It SHALL be served by FastAPI at `/chat`. The page has no sidebar or navigation — it is a full-screen chat interface. The chat widget SHALL continue to function correctly after shadcn/ui CSS custom properties are added to `frontend/src/index.css`. The chat widget's visual styles SHALL NOT depend on CSS custom property values introduced by shadcn/ui (e.g. `--primary`, `--background`) — all chat widget styles SHALL use Tailwind utility classes directly, ensuring the widget is unaffected by token changes.

#### Scenario: Chat widget renders correctly after design token migration
- **WHEN** shadcn/ui CSS variables are present in `frontend/src/index.css`
- **THEN** the customer chat widget's visual appearance (bubble colors, input, layout) is unchanged from before the migration

#### Scenario: Chat widget entry point is unaffected by admin component changes
- **WHEN** `frontend/src/components/ui/index.tsx` is replaced by shadcn component files
- **THEN** the chat widget builds and renders without errors (it does not import from `components/ui`)

### Requirement: Email gate resolves primary identity on customer lookup
On first load, the customer chat UI SHALL display an email + name form (Shadcn Card). On submit, it SHALL first call `GET /customers?email={email}` to look up the existing customer. If a customer is found and is an alias linked to a primary, the UI SHALL use the primary's `id` for the conversation. If no customer exists, it SHALL call `POST /customers` to create one. Finally, it SHALL call `POST /chat/conversations` with `platform="web"` and the resolved customer ID. On success, the conversation thread view is shown and the `conversation_id` is stored in `sessionStorage`.

#### Scenario: Returning customer in same browser session
- **WHEN** a customer refreshes the page and `sessionStorage` contains a `conversation_id`
- **THEN** the email gate is skipped and the conversation thread is shown directly

#### Scenario: New customer submits email
- **WHEN** the customer submits their name and email and no existing customer is found
- **THEN** a new customer is created, a conversation is created with that customer ID, and the chat thread renders

#### Scenario: Existing customer with linked primary
- **WHEN** the customer submits an email that matches a linked alias (customer B linked to primary A)
- **THEN** the conversation is created with primary A's customer ID, ensuring the agent sees the unified identity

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
