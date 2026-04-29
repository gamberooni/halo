## ADDED Requirements

### Requirement: Customer entity stores client profile data
The system SHALL define a `Customer` Pydantic `BaseModel` in `booking_agent.domain.customers.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `is_active: bool`, `preferred_channel: Platform | None`, `preferred_channel_manual: bool`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all customers. `is_active` defaults to `True`. `preferred_channel` defaults to `None`. `preferred_channel_manual` defaults to `False`. The model SHALL expose a `new(name, email, phone)` classmethod and a `to_orm()` method. The `notes` field has been removed.

#### Scenario: Create customer without notes field
- **WHEN** `Customer.new("Bob", "bob@example.com", None)` is called
- **THEN** a `Customer` with a unique id, `is_active=True`, `preferred_channel=None`, `preferred_channel_manual=False` is returned

### Requirement: CustomerDAO persists customer data including soft deletion
The system SHALL define a `CustomerDAO(@dataclass, session: AsyncSession)` in `booking_agent.domain.customers.dao` with methods: `create(customer) -> Customer`, `get_by_id(id) -> Customer | None`, `get_by_email(email) -> Customer | None`, `list_all(include_inactive: bool = False) -> list[Customer]`, `update(customer) -> Customer`, `deactivate(id) -> bool`, `reactivate(id) -> bool`.

`list_all` SHALL return only active customers by default (`is_active = True`). When `include_inactive=True`, all records are returned. `deactivate` sets `is_active = False`. `reactivate` sets `is_active = True`. There is no hard-delete — records are retained.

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

### Requirement: CustomerService manages customer operations with deduplication
The system SHALL define a `CustomerService(@dataclass, session: AsyncSession)` in `booking_agent.domain.customers.service` with methods: `create(name, email, phone) -> Customer`, `get_or_create(name, email, phone) -> Customer`, `get(customer_id) -> Customer`, `list(include_inactive: bool = False) -> list[Customer]`, `update(customer_id, name, email, phone) -> Customer`, `deactivate(customer_id) -> bool`, `reactivate(customer_id) -> bool`. The `notes` parameter has been removed from `create`, `get_or_create`, and `update`.

`get_or_create` SHALL look up the customer by email first (active or inactive); if found, return the existing record. If not found, create a new one. It SHALL raise `ValueError` for not-found operations on `get`, `update`, `deactivate`, and `reactivate`.

#### Scenario: get_or_create with existing email returns existing customer
- **WHEN** a customer with email "bob@example.com" already exists and `get_or_create("Bob", "bob@example.com", None)` is called
- **THEN** the existing customer is returned without creating a new record

#### Scenario: get_or_create with new email creates customer
- **WHEN** no customer with email "new@example.com" exists and `get_or_create("New", "new@example.com", None)` is called
- **THEN** a new customer is created and returned

#### Scenario: deactivate non-existent customer raises ValueError
- **WHEN** `deactivate("nonexistent")` is called
- **THEN** `ValueError` is raised

## REMOVED Requirements

### Requirement: Customer notes column
**Reason**: Replaced by individual staff notes in `customer_notes` table with full CRUD and author tracking.
**Migration**: Existing `notes` column data is dropped via Alembic migration. Staff should use the new staff notes feature instead.
