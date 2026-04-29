## MODIFIED Requirements

### Requirement: Chat history view lists all conversations with status
The chat history view SHALL list all conversations in a table with columns: customer name, customer email (secondary gray text), platform, status (badge: active/pending/human/resolved), last updated. Clicking a row opens a read-only message thread panel showing the full conversation, with customer, assistant, and staff messages visually distinguished by role.

A fuse.js fuzzy search bar SHALL appear between the page header and the table, filtering conversations by `customer_name`, `customer_email`, `customer_phone`, `platform`, and `status`.

Status filter tabs SHALL appear between the search bar and the table: All / Active / Pending Human / Resolved. Only one tab is active at a time. The active tab and the search query SHALL be applied together (intersection).

#### Scenario: Search by customer email
- **WHEN** staff types "john@" in the chat history search bar
- **THEN** only conversations with a customer email containing "john@" are shown

#### Scenario: Status tab filters conversations
- **WHEN** staff clicks the "Pending Human" tab
- **THEN** only conversations with status `pending_human` are shown

#### Scenario: Search and status tab combined
- **WHEN** staff clicks the "Active" tab and types "alice" in the search bar
- **THEN** only active conversations with a customer name/email/phone matching "alice" are shown

#### Scenario: Customer email shown in table
- **WHEN** the chat history table is rendered
- **THEN** each row shows the customer name prominently with the customer email displayed below it in smaller gray text

### Requirement: Live Queue view shows escalated conversations with handover summaries
The admin SPA SHALL include a Live Queue view listing all conversations with `status=pending_human` or `status=human_active`. The backend SHALL return only matching conversations when `status` filter is provided. Each item is a Card showing:
- **Customer name and email** (fetched from the enriched `ConversationOut`)
- Platform
- Time since escalation
- **Bottleneck** (prominent, coloured highlight): the reason the agent could not resolve
- **Current ask** (prominent): what the customer wants right now
- Expandable section: full `HandoverSummary.full_summary_text`
- "Take over" button (sets `status=human_active`, opens the reply panel)
- "View history" link (opens the full message thread)

When a staff member clicks "Take over", a split panel opens:
- Left: full scrollable message thread (all roles rendered distinctly — customer / assistant / staff)
- Right: text input with send button calling `POST /chat/staff-message`; a "Return to agent" button calling `POST /chat/conversations/{id}/return-to-agent`

The Live Queue subscribes to `GET /admin/notifications` SSE on mount. New escalation events add a card to the top of the queue without a page reload.

#### Scenario: Customer name shown instead of ID
- **WHEN** a pending conversation is displayed in the Live Queue
- **THEN** the card shows the customer name and email, not the truncated customer ID

#### Scenario: Status filter limits backend response
- **WHEN** the Live Queue fetches `GET /chat/conversations?status=pending_human,human_active`
- **THEN** only conversations with those statuses are returned (not all conversations)
