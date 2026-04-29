## ADDED Requirements

### Requirement: Platform enum defines supported messaging channels
The system SHALL define a `Platform` string enum in `booking_agent.domain.chat.models` with values: `web`, `whatsapp`, `instagram`, `telegram`. This enum is used on both `Conversation` and as the column type in the DB.

### Requirement: ConversationStatus enum defines the human-in-the-loop lifecycle
The system SHALL define a `ConversationStatus` string enum in `booking_agent.domain.chat.models` with values: `active`, `pending_human`, `human_active`, `resolved`.

- `active` — agent is handling all messages
- `pending_human` — escalated; agent paused; conversation awaiting staff claim
- `human_active` — a staff member has claimed and is replying directly
- `resolved` — conversation closed

### Requirement: MessageRole enum includes staff role
The system SHALL define a `MessageRole` string enum with values: `customer`, `assistant`, `staff`. The `staff` role is used for messages sent by human staff members during a takeover.

### Requirement: Conversation entity represents a chat thread
The system SHALL define a `Conversation` Pydantic `BaseModel` with fields: `id: str`, `customer_id: str`, `platform: Platform`, `platform_conversation_id: str | None`, `status: ConversationStatus`, `handover_summary: str | None`, `created_at: datetime`, `updated_at: datetime`. `status` defaults to `ConversationStatus.ACTIVE`. `handover_summary` is `None` until the first escalation, then stores the JSON-serialised `HandoverSummary`. The model SHALL expose a `new(customer_id, platform, platform_conversation_id)` classmethod and a `to_orm()` method.

#### Scenario: Create web conversation
- **WHEN** `Conversation.new(customer_id="c1", platform=Platform.WEB, platform_conversation_id=None)` is called
- **THEN** a `Conversation` with a unique id, `platform="web"`, and `status="active"` is returned

#### Scenario: Unique constraint on platform + platform_conversation_id
- **WHEN** two conversations share the same `platform` and `platform_conversation_id`
- **THEN** the DAO raises an integrity error on the second insert

### Requirement: Message entity represents a single message in a conversation
The system SHALL define a `Message` Pydantic `BaseModel` with fields: `id: str`, `conversation_id: str`, `role: MessageRole`, `content: str`, `created_at: datetime`. Messages are immutable — no `updated_at`. The model SHALL expose a `new(conversation_id, role, content)` classmethod and a `to_orm()` method.

#### Scenario: Create customer message
- **WHEN** `Message.new(conversation_id="conv1", role=MessageRole.CUSTOMER, content="I'd like to book a facial")` is called
- **THEN** a `Message` with a unique id is returned

#### Scenario: Create staff message
- **WHEN** `Message.new(conversation_id="conv1", role=MessageRole.STAFF, content="Hi Sarah, let me check that for you")` is called
- **THEN** a `Message` with `role="staff"` is returned

### Requirement: ConversationDAO persists conversation data including status updates
The system SHALL define a `ConversationDAO(@dataclass, session: AsyncSession)` with methods: `create(conversation) -> Conversation`, `get_by_id(id) -> Conversation | None`, `get_by_platform(platform, platform_conversation_id) -> Conversation | None`, `list_by_customer(customer_id) -> list[Conversation]`, `update_status(conversation_id, status) -> Conversation`, `set_handover_summary(conversation_id, summary_json) -> Conversation`, `list_by_status(status) -> list[Conversation]`.

#### Scenario: Resume existing web conversation
- **WHEN** `get_by_platform(Platform.WEB, None)` is called when multiple web conversations exist
- **THEN** all matching conversations are returned (web conversations use id as discriminator, not platform_conversation_id)

#### Scenario: List pending conversations
- **WHEN** two conversations have `status="pending_human"` and one has `status="active"`
- **THEN** `list_by_status(ConversationStatus.PENDING_HUMAN)` returns exactly the two pending ones

### Requirement: MessageDAO persists message data
The system SHALL define a `MessageDAO(@dataclass, session: AsyncSession)` with methods: `create(message) -> Message`, `list_by_conversation(conversation_id) -> list[Message]` (ordered by `created_at` ascending).

#### Scenario: List messages in order
- **WHEN** three messages exist for a conversation
- **THEN** `list_by_conversation` returns them in chronological order

### Requirement: ChatService orchestrates conversation and message operations
The system SHALL define a `ChatService(@dataclass, session: AsyncSession)` with a `_conv_dao` and `_msg_dao` constructed in `__post_init__`. Methods: `get_or_create_conversation(customer_id, platform, platform_conversation_id) -> Conversation`, `add_message(conversation_id, role, content) -> Message`, `get_history(conversation_id) -> list[Message]`, `get_conversation(conversation_id) -> Conversation`, `update_status(conversation_id, status) -> Conversation`, `set_handover_summary(conversation_id, summary_json) -> Conversation`, `list_pending() -> list[Conversation]`.

`get_or_create_conversation` for `platform=web` SHALL always create a new conversation (web sessions are per-load). For other platforms, it SHALL look up by `platform_conversation_id` first and create only if not found.

#### Scenario: Web always creates new conversation
- **WHEN** `get_or_create_conversation(customer_id, Platform.WEB, None)` is called twice
- **THEN** two separate conversations are created

#### Scenario: Social platform resumes existing conversation
- **WHEN** `get_or_create_conversation(customer_id, Platform.WHATSAPP, "wa-thread-123")` is called twice with the same `platform_conversation_id`
- **THEN** the same conversation is returned both times

### Requirement: Message history is convertible to pydantic-ai format
The system SHALL expose a helper `messages_to_pydantic_ai(messages: list[Message]) -> list[ModelMessage]` in `booking_agent.domain.chat.service` that converts stored `Message` records into the `pydantic_ai.messages.ModelMessage` format required by `agent.run(message_history=...)`. Only `customer` and `assistant` role messages are included; `staff` messages are excluded from the agent history to avoid confusing the agent about prior human responses.
