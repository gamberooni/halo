## ADDED Requirements

### Requirement: Customer link table stores primary-to-alias relationships
The system SHALL define a `customer_links` table with columns: `id: str` (PK, UUID), `primary_customer_id: str` (FK → customers.id, NOT NULL), `linked_customer_id: str` (FK → customers.id, NOT NULL, UNIQUE), `linked_by: str | None` (FK → users.id, nullable), `created_at: datetime`. A UNIQUE constraint on `linked_customer_id` SHALL ensure each customer can only be linked to one primary. A CHECK constraint SHALL prevent `primary_customer_id = linked_customer_id`. Circular chains SHALL be prevented at the application layer (no customer's primary can itself be linked to another primary).

#### Scenario: Link two customers
- **WHEN** admin links customer B as an alias of primary customer A
- **THEN** a row is inserted into `customer_links` with `primary_customer_id=A.id`, `linked_customer_id=B.id`, and `linked_by=admin_user.id`

#### Scenario: Prevent double-linking
- **WHEN** customer B is already linked to primary A and admin attempts to link B to a different primary C
- **THEN** the operation fails with a conflict error because `linked_customer_id` must be unique

#### Scenario: Prevent self-link
- **WHEN** admin attempts to link customer A to itself as primary
- **THEN** the operation fails with a validation error

### Requirement: resolve_to_primary returns primary customer or self
The system SHALL provide a `resolve_to_primary(session, customer_id) -> Customer` function that: checks the `customer_links` table for a row where `linked_customer_id = customer_id`; if found, returns the customer record for `primary_customer_id`; if not found, returns the customer record for `customer_id` itself. This function SHALL be called at the entry point of all customer-facing lookups.

#### Scenario: Linked customer resolves to primary
- **WHEN** customer B is linked to primary A and `resolve_to_primary(session, B.id)` is called
- **THEN** customer A is returned

#### Scenario: Unlinked customer resolves to self
- **WHEN** customer C has no entry in `customer_links` and `resolve_to_primary(session, C.id)` is called
- **THEN** customer C is returned

#### Scenario: Primary customer resolves to self
- **WHEN** customer A is a primary for linked customers and `resolve_to_primary(session, A.id)` is called
- **THEN** customer A is returned (primaries are never linked to another primary)

### Requirement: CustomerLinkDAO manages link lifecycle
The system SHALL define a `CustomerLinkDAO(@dataclass, session: AsyncSession)` with methods: `link(primary_id, linked_id, admin_user_id) -> CustomerLink`, `unlink(linked_id) -> bool`, `get_primary_for(linked_id) -> Customer | None`, `get_linked_ids(primary_id) -> list[str]`. `unlink` SHALL delete the link row — it does not delete customer records. `get_linked_ids` SHALL return all `linked_customer_id` values for a given primary.

#### Scenario: Unlink removes the relationship
- **WHEN** customer B is linked to primary A and `unlink(B.id)` is called
- **THEN** the link row is deleted, B becomes an independent customer again, and all of B's original data (appointments, conversations) remains intact

#### Scenario: Unlink non-existent link returns False
- **WHEN** `unlink("nonexistent_id")` is called for a customer with no link
- **THEN** `False` is returned

### Requirement: CustomerMergeService provides two-phase merge flow
The system SHALL define a `CustomerMergeService(@dataclass, session: AsyncSession)` with methods: `preview(primary_id, linked_id) -> MergePreviewResponse` and `execute(primary_id, linked_id, admin_user_id) -> CustomerLink`. `preview` SHALL return a summary of both customer records including: profile fields (name, email, phone, platform IDs), appointment counts, conversation counts, note counts, and blast history counts — without modifying any data. `execute` SHALL create the link row and return it. Both methods SHALL validate that neither customer is already linked in a conflicting way.

#### Scenario: Preview shows combined data summary
- **WHEN** `preview(A.id, B.id)` is called where A has 3 appointments and B has 1 appointment
- **THEN** the response includes A's profile, B's profile, and a summary showing `appointments: 4` (3+1)

#### Scenario: Execute creates link after preview
- **WHEN** `execute(A.id, B.id, admin_user.id)` is called and no conflicts exist
- **THEN** a `customer_links` row is created and the link is returned

### Requirement: CustomerService integrates link resolution
`CustomerService.get(customer_id)` SHALL resolve through `resolve_to_primary()` before returning. `CustomerService.get_or_create(name, email, phone)` SHALL resolve the found customer through `resolve_to_primary()` before returning. New methods `link(primary_id, linked_id, admin_id) -> CustomerLink`, `unlink(linked_id) -> bool`, `get_linked(primary_id) -> list[Customer]` SHALL delegate to `CustomerLinkDAO`.

#### Scenario: get on linked customer returns primary
- **WHEN** customer B is linked to primary A and `CustomerService.get(B.id)` is called
- **THEN** customer A is returned

#### Scenario: get_or_create on linked email returns primary
- **WHEN** customer B (linked to primary A) has email "bob@work.com" and `get_or_create("Bob", "bob@work.com", None)` is called
- **THEN** customer A is returned, not B

#### Scenario: get_linked returns all aliases
- **WHEN** primary A has linked customers B and C and `get_linked(A.id)` is called
- **THEN** a list containing B and C is returned

### Requirement: Agent can flag duplicate customers for admin review
The system SHALL provide a `flag_duplicate(primary_id, suspected_id, source: str)` tool that creates a suggested merge entry visible to admins. The suggestion SHALL include both customer IDs and the source (e.g., "agent-conversation"). The admin review queue SHALL list all flagged pairs with their profile summaries.

#### Scenario: Agent flags suspected duplicate via tool
- **WHEN** the agent calls `flag_duplicate(A.id, B.id, "agent-conversation")` during a chat
- **THEN** the suggestion is stored and appears in `GET /customers/merge/suggestions`

#### Scenario: Admin views suggested merges
- **WHEN** an admin calls `GET /customers/merge/suggestions`
- **THEN** all agent-flagged pairs are returned with profile summaries for review
