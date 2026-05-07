## Context

The booking agent currently identifies customers **solely by email** — there is no name search, phone search, or platform ID matching. The AI agent has zero customer disambiguation tools. Multiple customers with the same name are visually indistinguishable in the admin dashboard. The same person interacting via web and WhatsApp creates two separate customer records linked only by coincidence.

This design introduces a **soft-link identity model** backed by a `customer_links` table, platform identity columns, customer search capabilities for both agent and admin, and a two-phase admin merge flow. No existing data is modified — linking is purely additive.

## Goals / Non-Goals

**Goals:**
- Add `customer_links` table enabling non-destructive identity linking (link / unlink)
- Add platform identity columns (`whatsapp_id`, `messenger_id`, `instagram_id`) for deterministic cross-channel matching
- Add customer search methods (name, phone, platform ID) to `CustomerDAO`
- Give the agent a `search_customers` tool for conversational disambiguation
- Give the agent a `flag_duplicate` tool for suggesting merges
- Provide admin UI for previewing and executing links, with an undo (unlink) capability
- Show link indicators in customer list so admins can see which records are aliases
- Ensure all customer lookups (`get`, `get_or_create`) resolve to primary

**Non-Goals:**
- Automatic merge heuristics (same name + same phone → auto-suggest) — deferred to agent flagging
- Hard merge / FK-rewriting merge — soft link only
- Phone number normalization/validation — stored as-is
- Customer profile dedup at creation time — handled post-hoc via links
- Merging of linked customers across different primaries (no chain resolution beyond one hop)

## Decisions

### 1. Soft link over hard merge

**Decision**: Use a `customer_links` junction table rather than rewriting FKs across 6 dependent tables.

**Rationale**: Soft linking preserves all original data — appointments, conversations, notes, AI insights stay attached to their original `customer_id`. Undo is a single DELETE. No per-field conflict resolution UI needed (the admin just picks a primary). The tradeoff is that every customer lookup must pass through `resolve_to_primary()`, which adds a single indexed join.

**Alternative considered**: Hard merge with FK rewrites. Rejected because: destructive, complex per-field conflict resolution, hard to undo, higher risk of partial-failure during merge transaction.

### 2. Separate `customer_links` table over JSON column on Customer

**Decision**: A dedicated `customer_links` table with its own DAO.

**Rationale**: A JSON column (e.g., `linked_to_primary_id` on Customer) would require updating the primary record whenever a link is created. A separate table makes the relationship bidirectional and queryable from either side (`get_primary_for(linked_id)` and `get_linked_ids(primary_id)`). It also supports the UNIQUE constraint on `linked_customer_id` naturally.

### 3. `resolve_to_primary()` at the Service layer, not DAO

**Decision**: `CustomerService.get()` and `CustomerService.get_or_create()` call `resolve_to_primary()` before returning. The DAO remains a thin data access layer.

**Rationale**: The DAO already has a clear contract (single-table operations). Adding cross-table resolution to the DAO would blur that boundary. The Service is the natural orchestration point. Direct DAO callers (if any) get the raw record — but all agent and API paths go through the Service.

**Trade-off**: If someone writes code that calls `CustomerDAO.get_by_id()` directly instead of `CustomerService.get()`, they bypass link resolution. Mitigation: all agent tools and API routes use the Service; internal code paths are documented.

### 4. Two-phase merge (preview → execute) over single endpoint

**Decision**: `POST /customers/merge/preview` returns a non-mutating summary. `POST /customers/merge/execute` performs the link.

**Rationale**: The user explicitly required admin review even when there are no conflicts. A single endpoint forces the admin to commit without seeing what will happen. The preview shows combined appointment counts, conversation counts, and profile summaries so the admin can verify before executing.

### 5. Admin-only merge execution; agent can only flag

**Decision**: The agent's `flag_duplicate` tool creates a suggestion entry. Only admins can create actual links via the merge API.

**Rationale**: Merging identities is a trust decision that should stay human-driven. The agent is well-positioned to detect the *possibility* of a duplicate (customer says "oh I used my work email last time"), but it should never unilaterally link records.

### 6. Suggestion store: in-band vs separate table

**Decision**: Use a dedicated field/concept within the existing architecture — a `suggested_merge` entry stored as a structured record (can be a simple JSON column on customer or a lightweight separate table). The admin queue endpoint reads these.

**Rationale**: Avoids adding unnecessary schema weight. Flagged suggestions are best-effort hints, not critical data. If the agent flags a bad suggestion, the admin ignores it.

**Alternative considered**: Full `merge_suggestions` table. Rejected as over-engineering for a hint system.

## Data Model

```
customer_links
├── id                    PK UUID
├── primary_customer_id   FK → customers.id NOT NULL
├── linked_customer_id    FK → customers.id NOT NULL UNIQUE
├── linked_by             FK → users.id NULLABLE
├── created_at            datetime
└── CHECK: primary_customer_id ≠ linked_customer_id

customers (new columns)
├── whatsapp_id           TEXT NULLABLE INDEXED
├── messenger_id          TEXT NULLABLE INDEXED
├── instagram_id          TEXT NULLABLE INDEXED
└── phone                 INDEX ADDED (existing column)
```

**Constraint enforcement**: Circular chains (A→primary=B, B→primary=C) are prevented at the Service layer by checking that the proposed primary is not itself a linked alias. UNIQUE on `linked_customer_id` prevents double-linking.

## API Design

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/customers/merge/preview` | Returns non-mutating merge preview |
| POST | `/customers/merge/execute` | Creates `customer_links` row |
| DELETE | `/customers/merge/{linked_customer_id}` | Removes link (undo) |
| GET | `/customers/{id}/linked` | Lists aliases for a primary |
| POST | `/customers/merge/flag` | Agent-suggested duplicate |
| GET | `/customers/merge/suggestions` | Admin review queue |
| GET | `/customers?search={query}` | Name/email/phone search with link status |

The existing `GET /customers?email={email}` is retained. The new `?search=` parameter is additive — it searches name (ILIKE), email (exact), and phone (exact) simultaneously.

## Agent Integration

Two new tools registered on the agent:

1. **`search_customers(query: str)`** — searches name/email/phone, returns deduplicated results. Follows the existing tool output convention: display text for the customer + `[DATA]` section with UUIDs.

2. **`flag_duplicate(primary_id: str, suspected_id: str)`** — stores a suggestion. The agent uses this when a customer indicates they may have another account.

## Frontend

- **Customer list**: Each row shows a `↗ linked to <name>` badge when the customer is an alias. Toggle filter: "Show All", "Primary Only", "Aliases Only".
- **Customer detail**: "Linked Accounts" card shows linked aliases with name, email, phone. "Unlink" button per alias.
- **Merge page**: Two-column preview (primary | linked). Summary counts below. "Confirm Merge" button calls execute.
- **Suggested Merges**: Tab or section in customers listing agent-flagged pairs with Accept/Ignore actions.

## Risks / Trade-offs

| Risk | Mitigation |
|---|---|
| **Race condition on link**: Two admins try to link the same customer concurrently | UNIQUE constraint on `linked_customer_id` causes the second to fail cleanly |
| **Accidental link of wrong customer**: Admin links two unrelated customers | Unlink is trivial (DELETE row). All data preserved. Link history visible in admin audit |
| **Performance of resolve_to_primary**: Extra query on every customer lookup | Indexed FK lookup on `customer_links.linked_customer_id`; sub-millisecond |
| **Agent suggests false duplicate**: LLM hallucinates a merge suggestion | Suggestions are hints only, require admin review, no automated action taken |
| **customer-chat-ui doesn't resolve primary**: EmailGate uses raw customer_id | Spec explicitly requires primary resolution (see `customer-chat-ui` delta spec) |

## Migration Plan

1. Apply Alembic migration (new columns, new table, new index) — zero-downtime (additive only)
2. Deploy backend with new DAO methods, Service changes, and API endpoints
3. Update Meta webhook handler to populate platform ID fields
4. Deploy frontend with link indicators, merge page, suggested merges
5. Update agent system prompt to include `search_customers` and `flag_duplicate` usage guidance

**Rollback**: Migration is reversible (drop columns, drop table). No data is modified on existing records — unlinking restores original state.
