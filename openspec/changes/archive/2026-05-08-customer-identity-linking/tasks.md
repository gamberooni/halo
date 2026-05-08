## 1. Database Migration

- [x] 1.1 Create Alembic migration adding `whatsapp_id`, `messenger_id`, `instagram_id` columns to `customers` table (all TEXT nullable, each with B-tree index)
- [x] 1.2 Create Alembic migration adding `customer_links` table with columns: `id` (PK), `primary_customer_id` (FK→customers.id), `linked_customer_id` (FK→customers.id UNIQUE), `linked_by` (FK→users.id nullable), `created_at`; CHECK constraint preventing self-link
- [x] 1.3 Add B-tree index on `customers.phone` if not already present
- [x] 1.4 Run `make test-db-migrate` and verify migration applies cleanly against test DB (port 5433)

## 2. ORM Updates

- [x] 2.1 Add `CustomerLink` ORM class to `src/halo/infrastructure/orm.py` mapping to `customer_links` table
- [x] 2.2 Add `whatsapp_id`, `messenger_id`, `instagram_id` columns to existing `Customer` ORM class (Mapped[str | None] with index=True)
- [x] 2.3 Add `phone` column index to `Customer` ORM class via `Index(\"idx_customers_phone\", \"phone\")`
- [x] 2.4 Verify ORM imports resolve correctly (`from halo.infrastructure.orm import CustomerLink`)

## 3. Domain Model Updates — Customer

- [x] 3.1 Add `whatsapp_id: str | None`, `messenger_id: str | None`, `instagram_id: str | None` fields to `Customer` Pydantic model in `src/halo/domain/customers/models.py`
- [x] 3.2 Update `Customer.new()` classmethod to accept `whatsapp_id`, `messenger_id`, `instagram_id` keyword arguments (all default `None`)
- [x] 3.3 Update `Customer.to_orm()` to map the three new platform ID fields
- [x] 3.4 Update `_from_row()` in `dao.py` to map the three platform ID fields from ORM to domain model
- [x] 3.5 Write unit tests for `Customer.new()` with platform IDs and `to_orm()` round-trip

## 4. CustomerLink Domain Model and DAO

- [x] 4.1 Define `CustomerLink` Pydantic model in `src/halo/domain/customers/models.py` with fields: `id`, `primary_customer_id`, `linked_customer_id`, `linked_by`, `created_at`, plus `new()` classmethod and `to_orm()` method
- [x] 4.2 Define `CustomerLinkDAO` in `src/halo/domain/customers/dao.py` with methods: `link(primary_id, linked_id, admin_user_id) -> CustomerLink`, `unlink(linked_id) -> bool`, `get_primary_for(linked_id) -> Customer | None`, `get_linked_ids(primary_id) -> list[str]`
- [x] 4.3 Implement `resolve_to_primary(session, customer_id) -> Customer` function (module-level or on DAO) that checks `customer_links` and returns primary or self
- [x] 4.4 Write unit tests for `CustomerLinkDAO` (link, unlink, get_primary_for, get_linked_ids)
- [x] 4.5 Write unit tests for `resolve_to_primary` (linked resolves to primary, unlinked resolves to self, primary resolves to self)

## 5. CustomerDAO — New Search Methods

- [x] 5.1 Add `search_by_name(query: str) -> list[Customer]` method using ILIKE on active customers, ordered by name, LIMIT 20
- [x] 5.2 Add `search_by_phone(phone: str) -> list[Customer]` method using exact match on phone column (case-insensitive normalization), active customers only
- [x] 5.3 Add `get_by_platform_id(platform: str, platform_id: str) -> Customer | None` method routing to correct column based on platform parameter
- [x] 5.4 Write unit tests for all three new search methods

## 6. CustomerService — Link Resolution and Merge Operations

- [x] 6.1 Modify `CustomerService.get(customer_id)` to call `resolve_to_primary()` before returning
- [x] 6.2 Modify `CustomerService.get_or_create(name, email, phone)` to call `resolve_to_primary()` on the found customer before returning
- [x] 6.3 Modify `CustomerService.update()`, `deactivate()`, `reactivate()` to resolve to primary before operating (mutations always hit the canonical record)
- [x] 6.4 Add `CustomerService.link(primary_id, linked_id, admin_id) -> CustomerLink` method (validates neither is already linked conflictingly, creates link row)
- [x] 6.5 Add `CustomerService.unlink(linked_id) -> bool` method
- [x] 6.6 Add `CustomerService.get_linked(primary_id) -> list[Customer]` method
- [x] 6.7 Write unit tests for link/unlink/get_linked operations
- [x] 6.8 Write unit tests for get/get_or_create link resolution (linked customer returns primary)

## 7. CustomerMergeService — Preview and Execute

- [x] 7.1 Define `MergePreviewResponse` model (primary profile, linked profile, combined counts: appointments, conversations, notes, blasts)
- [x] 7.2 Define `CustomerMergeService(@dataclass, session: AsyncSession)` with `preview(primary_id, linked_id) -> MergePreviewResponse`
- [x] 7.3 Add `execute(primary_id, linked_id, admin_user_id) -> CustomerLink` method to `CustomerMergeService` (validates, calls `CustomerLinkDAO.link`)
- [x] 7.4 Write unit tests for preview (correct counts, no data mutation) and execute (link created)

## 8. Flagged Suggestions Storage

- [x] 8.1 Define `MergeSuggestion` domain model (fields: `customer_id`, `suspected_customer_id`, `source: str`, `created_at`)
- [x] 8.2 Implement lightweight suggestion store — options: JSON column on primary customer, in-memory store for initial implementation, or a simple list endpoint backed by a new DB table. Choose simplest viable option.
- [x] 8.3 Write unit tests for suggestion store (flag, list, accept removes suggestion)

## 9. API Endpoints

- [x] 9.1 Add `POST /customers/merge/preview` endpoint accepting `{primary_id, linked_id}`, returning `MergePreviewResponse`
- [x] 9.2 Add `POST /customers/merge/execute` endpoint accepting `{primary_id, linked_id}`, returning `CustomerLink`
- [x] 9.3 Add `DELETE /customers/merge/{linked_customer_id}` endpoint (unlink)
- [x] 9.4 Add `GET /customers/{id}/linked` endpoint returning list of linked alias customers
- [x] 9.5 Add `POST /customers/merge/flag` endpoint accepting `{primary_id, suspected_id}` for agent use
- [x] 9.6 Add `GET /customers/merge/suggestions` endpoint returning list of flagged pairs with profile summaries
- [x] 9.7 Modify `GET /customers` endpoint to support `?search=` query parameter (combines ILIKE name + exact email + exact phone), returning results with link status indicator (`linked_to`)
- [x] 9.8 Write integration tests for all new API endpoints

## 10. Agent Tools

- [x] 10.1 Implement `search_customers(ctx, query: str) -> str` tool function — searches by name/email/phone, deduplicates, returns disambiguation-friendly output with `[DATA]` section
- [x] 10.2 Implement `flag_duplicate(ctx, primary_id: str, suspected_id: str) -> str` tool function — stores suggestion, returns confirmation
- [x] 10.3 Register both tools on the agent in `src/halo/agent/tools/booking.py` (or new `src/halo/agent/tools/customers.py`)
- [x] 10.4 Update agent system prompt in `src/halo/agent/prompts/system.md` to instruct the agent on when and how to use `search_customers` for disambiguation and `flag_duplicate` for suggesting merges
- [x] 10.5 Write unit tests for agent tools (single match, multiple match, no match, flag duplicate)

## 11. Meta Webhook — Platform Identity Population

- [x] 11.1 Modify `_get_or_create_meta_customer()` in `src/halo/integrations/meta/webhook.py` to pass `whatsapp_id`, `messenger_id`, or `instagram_id` to `CustomerService.get_or_create()` (or update the customer after creation)
- [x] 11.2 Update `CustomerService.get_or_create()` to accept and populate platform ID fields on creation
- [x] 11.3 Handle the case where an existing customer is found but has `None` for the platform ID — update it to the sender's ID
- [x] 11.4 Write integration tests for Meta webhook customer creation with platform IDs

## 12. Frontend — Customer List and Detail

- [x] 12.1 Add linked-alias badge (`↗ linked to <name>`) to customer list rows, querying link status from API
- [x] 12.2 Add filter toggle to customer list: "Show All" / "Hide Linked Aliases" (default: show all)
- [x] 12.3 Add "Linked Accounts" section to customer detail page showing linked aliases with Unlink button per alias
- [x] 12.4 Add "Link Account" action to customer detail (opens merge page or modal)

## 13. Frontend — Merge UI

- [x] 13.1 Build merge preview page: customer A selector, customer B selector, two-column comparison showing profile fields and counts
- [x] 13.2 Add "Confirm Merge" button that calls `POST /customers/merge/execute` and redirects to the primary customer's detail page
- [x] 13.3 Add "Suggested Merges" tab/section in admin customers area showing agent-flagged pairs with Accept/Ignore actions
- [x] 13.4 Handle error states: merge conflict (already linked), network errors, validation errors

## 14. Frontend — Web Chat Primary Resolution

- [x] 14.1 Modify `EmailGate` component to call `GET /customers?email={email}` and use the returned customer ID (which is already resolved to primary via backend)
- [x] 14.2 Verify: when email matches a linked alias, the conversation is created with the primary customer ID

## 15. Integration Testing and Validation

- [x] 15.1 Write integration test: create two customers, link them, verify get returns primary, verify appointments are preserved on original records
- [x] 15.2 Write integration test: link then unlink, verify customer is independent again
- [x] 15.3 Write integration test: search_customers agent tool returns correct results for multiple scenarios
- [x] 15.4 Write integration test: merge preview returns correct combined counts
- [x] 15.5 Write integration test: merge execute creates link, verify GET /customers returns linked indicator
- [x] 15.6 Write integration test: web chat EmailGate resolves primary ID when email belongs to linked alias
- [x] 15.7 Run full test suite (`make check`) and verify all tests pass
- [x] 15.8 Run `make test-db-up && make test-db-migrate && make test && make test-db-down` to verify end-to-end
- [x] 15.9 Update `_ALL_TABLES` in `tests/conftest.py` and `ALL_TABLES` in `tests/integration/conftest.py` to include `customer_links` table
