## MODIFIED Requirements

### Requirement: Customer entity stores client profile data
The system SHALL define a `Customer` Pydantic `BaseModel` in `halo.domain.customers.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `is_active: bool`, `preferred_channel: Platform | None`, `preferred_channel_manual: bool`, `whatsapp_id: str | None`, `messenger_id: str | None`, `instagram_id: str | None`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all customers. `is_active` defaults to `True`. `preferred_channel` defaults to `None`. `preferred_channel_manual` defaults to `False`. Platform identity fields (`whatsapp_id`, `messenger_id`, `instagram_id`) all default to `None`. The model SHALL expose a `new(name, email, phone, whatsapp_id=None, messenger_id=None, instagram_id=None)` classmethod and a `to_orm()` method. The `notes` field has been removed.

#### Scenario: Create customer without notes field
- **WHEN** `Customer.new("Bob", "bob@example.com", None)` is called
- **THEN** a `Customer` with a unique id, `is_active=True`, `preferred_channel=None`, `preferred_channel_manual=False`, and all platform IDs as `None` is returned

#### Scenario: Create customer with WhatsApp ID
- **WHEN** `Customer.new("Maria", "maria@example.com", whatsapp_id="551199999999")` is called
- **THEN** the Customer has `whatsapp_id="551199999999"` and all other platform IDs as `None`

### Requirement: CustomerDAO persists customer data with search and platform lookup
The system SHALL define a `CustomerDAO(@dataclass, session: AsyncSession)` in `halo.domain.customers.dao` with methods: `create(customer) -> Customer`, `get_by_id(id) -> Customer | None`, `get_by_email(email) -> Customer | None`, `list_all(include_inactive: bool = False) -> list[Customer]`, `update(customer) -> Customer`, `deactivate(id) -> bool`, `reactivate(id) -> bool`, `search_by_name(query: str) -> list[Customer]`, `search_by_phone(phone: str) -> list[Customer]`, `get_by_platform_id(platform: str, platform_id: str) -> Customer | None`.

`list_all` SHALL return only active customers by default (`is_active = True`). When `include_inactive=True`, all records are returned. `deactivate` sets `is_active = False`. `reactivate` sets `is_active = True`. There is no hard-delete — records are retained.

`search_by_name` SHALL perform a case-insensitive partial match (`ILIKE '%query%'`) on active customers, ordered by name, limited to 20 results. `search_by_phone` SHALL perform an exact match on the `phone` column (case-insensitive normalization) for active customers. `get_by_platform_id` SHALL query the appropriate column (`whatsapp_id`, `messenger_id`, or `instagram_id`) based on the platform parameter, with no active-status filter.

#### Scenario: Lookup by email
- **WHEN** a customer with email "bob@example.com" exists and `get_by_email("bob@example.com")` is called
- **THEN** the matching customer is returned regardless of active status

#### Scenario: Lookup by unknown email returns None
- **WHEN** `get_by_email("unknown@example.com")` is called with no matching record
- **THEN** `None` is returned

#### Scenario: list_all excludes inactive by default
- **WHEN** one active and one inactive customer exist and `list_all()` is called
- **THEN** only the active customer is returned

#### Scenario: list_all with include_inactive returns all
- **WHEN** one active and one inactive customer exist and `list_all(include_inactive=True)` is called
- **THEN** both customers are returned

#### Scenario: deactivate sets is_active to False
- **WHEN** `deactivate("c1")` is called for an active customer
- **THEN** the customer's `is_active` becomes `False` and the record is retained in the database

#### Scenario: reactivate restores is_active to True
- **WHEN** `reactivate("c1")` is called for an inactive customer
- **THEN** the customer's `is_active` becomes `True`

#### Scenario: Search by partial name
- **WHEN** `search_by_name("john")` is called and active customers "John Smith" and "John Doe" exist
- **THEN** both are returned, ordered by name

#### Scenario: Search by phone
- **WHEN** `search_by_phone("5551234")` is called and an active customer with that phone exists
- **THEN** that customer is returned

#### Scenario: Platform ID lookup
- **WHEN** `get_by_platform_id("whatsapp", "551234567890")` is called and a customer with `whatsapp_id = "551234567890"` exists
- **THEN** that customer is returned regardless of active status

### Requirement: CustomerService manages customer operations with link resolution and deduplication
The system SHALL define a `CustomerService(@dataclass, session: AsyncSession)` in `halo.domain.customers.service` with methods: `create(name, email, phone) -> Customer`, `get_or_create(name, email, phone) -> Customer`, `get(customer_id) -> Customer`, `list(include_inactive: bool = False) -> list[Customer]`, `update(customer_id, name, email, phone) -> Customer`, `deactivate(customer_id) -> bool`, `reactivate(customer_id) -> bool`, `link(primary_id, linked_id, admin_id) -> CustomerLink`, `unlink(linked_id) -> bool`, `get_linked(primary_id) -> list[Customer]`. The `notes` parameter has been removed from `create`, `get_or_create`, and `update`.

`get_or_create` SHALL look up the customer by email first (active or inactive); if found, SHALL resolve through `resolve_to_primary()` and return the primary. If not found, create a new one. `get` SHALL also resolve through `resolve_to_primary()` before returning. `update`, `deactivate`, and `reactivate` SHALL operate on the resolved primary, not on linked aliases.

`link` SHALL create a `customer_links` row linking `linked_id` as an alias of `primary_id`, recording the admin user who performed the link. `unlink` SHALL delete the link row, restoring `linked_id` as an independent customer. `get_linked` SHALL return all customers linked to the given primary.

It SHALL raise `ValueError` for not-found operations on `get`, `update`, `deactivate`, `reactivate`, `link`, `unlink`, and `get_linked`.

#### Scenario: get_or_create with existing email returns primary
- **WHEN** customer B (linked to primary A) has email "bob@work.com" and `get_or_create("Bob", "bob@work.com", None)` is called
- **THEN** customer A is returned, not B

#### Scenario: get_or_create with new email creates customer
- **WHEN** no customer with email "new@example.com" exists and `get_or_create("New", "new@example.com", None)` is called
- **THEN** a new customer is created and returned

#### Scenario: get on linked customer returns primary
- **WHEN** customer B is linked to primary A and `get(B.id)` is called
- **THEN** customer A is returned

#### Scenario: deactivate non-existent customer raises ValueError
- **WHEN** `deactivate("nonexistent")` is called
- **THEN** `ValueError` is raised

#### Scenario: link creates relationship
- **WHEN** `link(A.id, B.id, admin_user.id)` is called for two unlinked customers
- **THEN** a `customer_links` row is created and returned

#### Scenario: unlink removes relationship
- **WHEN** `unlink(B.id)` is called for customer B linked to primary A
- **THEN** the link row is deleted and B is independent again

#### Scenario: get_linked returns aliases
- **WHEN** `get_linked(A.id)` is called for primary A with linked customers B and C
- **THEN** a list containing B and C is returned

## ADDED Requirements

### Requirement: CustomerService update operations target primary only
When `update`, `deactivate`, or `reactivate` are called with a `customer_id` that belongs to a linked alias, the operation SHALL first resolve to the primary customer and apply the mutation to the primary. This ensures that profile updates always affect the canonical record.

#### Scenario: Update on linked alias modifies primary
- **WHEN** customer B is linked to primary A and `update(B.id, name="New Name")` is called
- **THEN** primary A's name is updated to "New Name" and customer A is returned

#### Scenario: Deactivate on linked alias deactivates primary
- **WHEN** customer B is linked to primary A and `deactivate(B.id)` is called
- **THEN** primary A is deactivated
