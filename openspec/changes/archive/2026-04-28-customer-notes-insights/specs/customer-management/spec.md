## MODIFIED Requirements

### Requirement: Customer entity stores client profile data
The system SHALL define a `Customer` Pydantic `BaseModel` in `booking_agent.domain.customers.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `is_active: bool`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all customers. `is_active` defaults to `True`. The model SHALL expose a `new(name, email, phone)` classmethod and a `to_orm()` method. The `notes` field SHALL be removed.

#### Scenario: Create customer without notes field
- **WHEN** `Customer.new("Bob", "bob@example.com", None)` is called
- **THEN** a `Customer` with a unique id, `is_active=True`, and no notes field is returned

### Requirement: CustomerService manages customer operations with deduplication
The system SHALL define a `CustomerService(@dataclass, session: AsyncSession)` in `booking_agent.domain.customers.service` with methods: `create(name, email, phone) -> Customer`, `get_or_create(name, email, phone) -> Customer`, `get(customer_id) -> Customer`, `list(include_inactive: bool = False) -> list[Customer]`, `update(customer_id, name, email, phone) -> Customer`, `deactivate(customer_id) -> bool`, `reactivate(customer_id) -> bool`. The `notes` parameter SHALL be removed from `create`, `get_or_create`, and `update`.

#### Scenario: Create without notes
- **WHEN** `create("Bob", "bob@example.com", None)` is called
- **THEN** a customer is created with no notes field

## REMOVED Requirements

### Requirement: Customer notes column
**Reason**: Replaced by individual staff notes in `customer_notes` table with full CRUD and author tracking.
**Migration**: Existing `notes` column data is dropped via Alembic migration. Staff should use the new staff notes feature instead.
