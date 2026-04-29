## MODIFIED Requirements

### Requirement: Customer entity stores client profile data
The system SHALL define a `Customer` Pydantic `BaseModel` in `booking_agent.domain.customers.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `is_active: bool`, `preferred_channel: Platform | None`, `preferred_channel_manual: bool`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all customers. `is_active` defaults to `True`. `preferred_channel` defaults to `None`. `preferred_channel_manual` defaults to `False`. The model SHALL expose a `new(name, email, phone)` classmethod and a `to_orm()` method.

#### Scenario: Create customer without notes field
- **WHEN** `Customer.new("Bob", "bob@example.com", None)` is called
- **THEN** a `Customer` with a unique id, `is_active=True`, `preferred_channel=None`, `preferred_channel_manual=False` is returned
