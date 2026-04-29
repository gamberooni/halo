## Context

The Chat History page shows all conversations in a flat table with only customer names and no way to search or filter. When two customers share the same name, they are indistinguishable. The Live Queue page (`LiveQueuePage.tsx`) shows truncated customer IDs (e.g. `a3f2b1c0...`) because the `Conversation` interface only includes `customer_id`, not `customer_name`. Additionally, the Live Queue sends `?status=pending_human,human_active` to `GET /chat/conversations` but the backend ignores this param — the route handler (`api/routes/chat.py:23-34`) doesn't accept a `status` query param.

## Goals / Non-Goals

**Goals:**
- Enrich `ConversationOut` with `customer_email` and `customer_phone`
- Add server-side `status` filter to `GET /chat/conversations`
- Add fuse.js search to Chat History page
- Add status filter tabs to Chat History page
- Fix Live Queue to show customer name + email instead of truncated ID
- Display customer email under name in Chat History table

**Non-Goals:**
- Changing the conversation/chat data model
- Adding pagination (not needed yet)
- Modifying the chat WebSocket protocol

## Decisions

### 1. Enrich ConversationOut with customer email and phone

**Choice**: Add `customer_email: str | None` and `customer_phone: str | None` to `ConversationOut`. Populate in `list_conversations` route by reading from the already-fetched `Customer` object.

**Rationale**: The route already fetches the `Customer` record for `customer_name`. Adding email/phone is zero extra queries — just reading two more fields.

### 2. Server-side status filtering with comma-separated values

**Choice**: Accept `status: str | None = Query(None)` in `list_conversations`. Parse comma-separated values, convert to `ConversationStatus` enums, pass to new `ConversationDAO.list_by_statuses()` using `IN()`.

**Alternatives considered**:
- Client-side filtering only — Live Queue would still fetch ALL conversations every 10 seconds, wasting bandwidth
- Multiple `status` query params (`?status=pending_human&status=human_active`) — FastAPI supports this via `Query(None)` with `list[str]`, but comma-separated is simpler for the frontend URL

**Rationale**: Server-side filtering is correct here because the Live Queue polls every 10 seconds. Fetching all conversations each time is wasteful. The status filter is also useful for the Chat History page's status tabs.

### 3. ConversationDAO.list_by_statuses() using SQLAlchemy in_()

**Choice**:
```python
async def list_by_statuses(self, statuses: list[ConversationStatus]) -> list[Conversation]:
    stmt = select(ConversationORM).where(ConversationORM.status.in_(statuses))...
```

**Rationale**: Single query, efficient, and leverages SQLAlchemy's built-in `in_()`.

### 4. Chat History search via fuse.js

**Choice**: Fuse instance configured with keys `["customer_name", "customer_email", "customer_phone", "platform", "status"]` and threshold 0.3.

**Rationale**: Consistent with the employee/customer fuzzy search pattern. The search bar and status filter tabs are applied together as intersection filters.

### 5. Status filter tabs as client-side toggle

**Choice**: Four tabs (All / Active / Pending Human / Resolved) rendered as toggle buttons. Active tab filters the conversation list client-side. Combined with search query via intersection.

**Alternatives considered**:
- Server-side tab switching (re-fetch on tab change) — overkill, all conversations are already loaded
- Multi-select status filter — tabs are simpler for single-select status filtering

**Rationale**: The Chat History page loads all conversations on mount. Client-side tab filtering is instant with no network cost.

### 6. Live Queue fix: use customer_name from enriched API

**Choice**: Add `customer_name`, `customer_email`, `customer_phone` to the `Conversation` interface in `LiveQueuePage.tsx`. Replace `{c.customer_id.slice(0, 8)}...` with `{c.customer_name ?? "Unknown"}` and show email as secondary text.

**Rationale**: Minimal change — the API now returns this data, the frontend just needs to use it.

## Risks / Trade-offs

- **[Breaking change for ConversationOut consumers]** → Adding optional fields (`str | None`) is backward-compatible. Existing consumers ignore new fields.
- **[LLM/LLM status filtering accuracy]** → The `status` param parsing must validate status strings. Invalid values should return 422 (FastAPI handles this if we use a typed list).
- **[Chat History loading all conversations]** → Acceptable for now. If conversations exceed ~5000, pagination would be needed. Not in scope.
