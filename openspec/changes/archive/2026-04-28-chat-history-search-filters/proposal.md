## Why

The Chat History page only displays customer names in the table, making it impossible to distinguish customers with identical names. There is no way to search conversations by customer email, phone, or status. Additionally, the Live Queue page shows truncated customer IDs instead of customer names, making it hard for staff to identify who needs help. The backend `GET /chat/conversations` endpoint also ignores the `status` query parameter sent by the Live Queue, returning all conversations instead of just pending ones.

## What Changes

- Enrich `ConversationOut` API response with `customer_email` and `customer_phone` fields
- Add `status` query parameter support to `GET /chat/conversations` for server-side filtering
- Add `list_by_statuses()` method to `ConversationDAO`
- Add fuse.js search bar to Chat History page (search by customer name, email, phone, platform, status)
- Add status filter tabs to Chat History page (All / Active / Pending Human / Resolved)
- Display customer email as secondary text under the customer name in Chat History table
- Fix Live Queue to show customer name and email instead of truncated customer ID

## Capabilities

### New Capabilities
- `conversation-status-filter`: Server-side filtering of conversations by comma-separated status values via `GET /chat/conversations?status=pending_human,human_active`

### Modified Capabilities
- `admin-dashboard`: Chat History view gains search bar, status filter tabs, and customer email display. Live Queue shows customer name instead of ID.
- `customer-management`: `ConversationOut` response model gains `customer_email` and `customer_phone` fields

## Impact

- **Backend API**: `GET /chat/conversations` accepts `status` query param and returns enriched customer data
- **Backend domain**: `ConversationDAO` gains `list_by_statuses()` method
- **Backend models**: `ConversationOut` gains `customer_email`, `customer_phone` fields
- **Frontend**: `ChatHistoryPage.tsx` — search bar, status tabs, email display. `LiveQueuePage.tsx` — show customer name + email instead of ID
- **Frontend dependency**: `fuse.js` (shared with employee-fuzzy-search change)
- **No database changes**: no migrations needed — customer data already exists
