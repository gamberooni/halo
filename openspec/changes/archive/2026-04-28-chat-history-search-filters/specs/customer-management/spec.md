## MODIFIED Requirements

### Requirement: Customer entity stores client profile data
The system SHALL define a `Customer` Pydantic `BaseModel` in `booking_agent.domain.customers.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `is_active: bool`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all customers. `is_active` defaults to `True`. The model SHALL expose a `new(name, email, phone)` classmethod and a `to_orm()` method. The `notes` field SHALL be removed.

#### Scenario: Create customer without notes
- **WHEN** `Customer.new("Bob", "bob@example.com", None)` is called
- **THEN** a `Customer` with a unique id, `is_active=True` is returned

### Requirement: CustomerDAO persists customer data including soft deletion
The system SHALL define a `CustomerDAO(@dataclass, session: AsyncSession)` in `booking_agent.domain.customers.dao` with methods: `create(customer) -> Customer`, `get_by_id(id) -> Customer | None`, `get_by_email(email) -> Customer | None`, `list_all(include_inactive: bool = False) -> list[Customer]`, `update(customer) -> Customer`, `deactivate(id) -> bool`, `reactivate(id) -> bool`.

`list_all` SHALL return only active customers by default (`is_active = True`). When `include_inactive=True`, all records are returned. `deactivate` sets `is_active = False`. `reactivate` sets `is_active = True`. There is no hard-delete — records are retained.

#### Scenario: Lookup by email
- **WHEN** a customer with email "bob@example.com" exists and `get_by_email("bob@example.com")` is called
- **THEN** the matching customer is returned regardless of active status

#### Scenario: list_all excludes inactive by default
- **WHEN** one active and one inactive customer exist and `list_all()` is called
- **THEN** only the active customer is returned
