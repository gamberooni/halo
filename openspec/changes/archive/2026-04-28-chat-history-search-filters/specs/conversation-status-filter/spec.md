## ADDED Requirements

### Requirement: Conversation list supports server-side status filtering
The `GET /chat/conversations` endpoint SHALL accept an optional `status` query parameter containing a comma-separated list of conversation statuses (e.g. `pending_human,human_active`). When provided, only conversations matching any of the given statuses SHALL be returned. When not provided, all conversations SHALL be returned as before. The `ConversationDAO` SHALL expose a `list_by_statuses(statuses: list[ConversationStatus])` method using SQLAlchemy `in_()` filtering.

#### Scenario: Filter by single status
- **WHEN** `GET /chat/conversations?status=pending_human` is called
- **THEN** only conversations with status `pending_human` are returned

#### Scenario: Filter by multiple statuses
- **WHEN** `GET /chat/conversations?status=pending_human,human_active` is called
- **THEN** only conversations with status `pending_human` or `human_active` are returned

#### Scenario: No status filter returns all
- **WHEN** `GET /chat/conversations` is called without a `status` parameter
- **THEN** all conversations are returned
