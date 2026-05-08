## Why

Multiple customers can share the same name, creating confusion in the admin dashboard and making it impossible for the AI agent to disambiguate customers conversationally. Additionally, the same person interacting via different channels (web, WhatsApp, Messenger) currently creates fragmented customer records identified only by email, with no mechanism to link them into a unified identity.

## What Changes

- **New `customer_links` table** — soft-link model where one customer record serves as primary and others as linked aliases. No destructive merges — all original records are preserved with their FKs intact. Every customer lookup resolves through `resolve_to_primary()`.
- **New identity columns on `customers`** — `whatsapp_id`, `messenger_id`, `instagram_id` as explicit platform identity fields, enabling deterministic cross-channel matching. `phone` column gets a DB index for search performance.
- **New DAO search methods** — `search_by_name`, `search_by_phone`, `get_by_platform_id` on `CustomerDAO` for use by the agent and admin API.
- **New agent tool `search_customers`** — the agent can search by name/phone/email and disambiguate conversationally when multiple matches exist.
- **`get_or_create` resolves links** — email/phone lookups route through `resolve_to_primary()`, so returning customers are always matched to their primary identity.
- **Agent can flag duplicates** — agent suggests merges during conversation; flagged pairs appear in admin review queue.
- **Merge admin UI** — two-phase preview → confirm flow. Customer list shows link badges with show/hide toggle. Customer detail shows "Linked Accounts" section. "Suggested Merges" queue for agent-flagged pairs.
- **New API endpoints** — `POST /customers/merge/preview`, `POST /customers/merge/execute`, `DELETE /customers/merge/{linked_id}`, `GET /customers/{id}/linked`, `POST /customers/merge/flag`, `GET /customers/merge/suggestions`.

## Capabilities

### New Capabilities
- `customer-identity-linking`: Soft-link model allowing multiple customer records to be linked under a primary identity, with full audit trail and trivial undo
- `customer-search-disambiguation`: Agent and admin can search customers by name, phone, or platform ID. Agent disambiguates conversationally when multiple results exist
- `customer-platform-identity`: Explicit platform identity fields (whatsapp_id, messenger_id, instagram_id) for deterministic cross-channel matching

### Modified Capabilities
- `customer-management`: Customer model gains three new platform ID columns. `get_or_create` resolves through `resolve_to_primary()`. New `link`/`unlink`/`get_linked` operations on `CustomerService`
- `agent-core`: New `search_customers` tool registered on the agent, enabling customer disambiguation during conversation
- `customer-chat-ui`: Web chat EmailGate lookup must resolve primary identity after linking

## Impact

- **Domain**: `domain/customers/models.py` (new fields), `domain/customers/dao.py` (new search + link methods), `domain/customers/service.py` (link/unlink + resolve_to_primary)
- **New domain**: `domain/customers/link_service.py` (`CustomerLinkService`) or inline in service
- **ORM**: `infrastructure/orm.py` (new `CustomerLink` table, new columns on `CustomerORM`)
- **Agent**: `agent/tools/booking.py` (new `search_customers` tool, new `flag_duplicate` tool), `agent/deps.py` (if new service needed)
- **API**: `api/routes/customers.py` or new `api/routes/customer_links.py` (6 new endpoints)
- **Frontend**: Customer list, customer detail, merge page, suggested merges queue
- **Database**: New `customer_links` table, 3 new columns on `customers`, 1 new index on `customers(phone)`
- **Migration**: One Alembic migration for new schema
- **No breaking changes** — all existing APIs and behaviors are preserved; linking is purely additive
