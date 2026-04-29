## 1. Backend: Enrich ConversationOut

- [x] 1.1 Add `customer_email: str | None` and `customer_phone: str | None` to `ConversationOut` in `src/booking_agent/api/models/chat.py`
- [x] 1.2 Update `ConversationOut.from_domain()` to accept `customer_email` and `customer_phone` parameters
- [x] 1.3 Update `list_conversations` in `src/booking_agent/api/routes/chat.py` to pass `customer.email` and `customer.phone` into `ConversationOut.from_domain()`

## 2. Backend: Server-Side Status Filter

- [x] 2.1 Add `list_by_statuses(statuses: list[ConversationStatus]) -> list[Conversation]` to `ConversationDAO` using SQLAlchemy `in_()` filter
- [x] 2.2 Add `list_by_statuses` passthrough to `ChatService`
- [x] 2.3 Add `status: str | None = Query(None)` param to `list_conversations` route; parse comma-separated values, convert to `ConversationStatus` enums, call `list_by_statuses` when provided; fall back to `list_all` when not provided

## 3. Frontend: Chat History Page

- [x] 3.1 Add `customer_email` and `customer_phone` to the `Conversation` interface in `ChatHistoryPage.tsx`
- [x] 3.2 Display `customer_email` as secondary gray text under the customer name in each table row
- [x] 3.3 Add `searchQuery` state and `useMemo` Fuse instance (keys: customer_name, customer_email, customer_phone, platform, status; threshold: 0.3) — install fuse.js if not already done
- [x] 3.4 Add search `<Input>` between the header and the table with placeholder "Search by name, email, phone, platform, or status..."
- [x] 3.5 Add status filter tabs (All / Active / Pending Human / Resolved) as toggle buttons between search bar and table
- [x] 3.6 Derive `displayedConversations` by intersecting status tab filter with fuse search results
- [x] 3.7 Show "No conversations found" when filters yield no results

## 4. Frontend: Live Queue Page Fix

- [x] 4.1 Add `customer_name`, `customer_email`, `customer_phone` to the `Conversation` interface in `LiveQueuePage.tsx`
- [x] 4.2 Replace `c.customer_id.slice(0, 8)...` (line 49) with `c.customer_name ?? "Unknown"`
- [x] 4.3 Add customer email as secondary text below the name for disambiguation

## 5. Verification

- [x] 5.1 Verify `GET /chat/conversations` returns `customer_email` and `customer_phone` in response
- [x] 5.2 Verify `GET /chat/conversations?status=pending_human` returns only pending conversations
- [x] 5.3 Verify `GET /chat/conversations?status=pending_human,human_active` returns both statuses
- [x] 5.4 Verify Chat History search works by name, email, phone, platform, and status
- [x] 5.5 Verify status filter tabs work and intersect with search query
- [x] 5.6 Verify Live Queue shows customer name and email instead of truncated ID
- [x] 5.7 Verify Live Queue only fetches pending/human_active conversations (not all)
