## ADDED Requirements

### Requirement: Service entity represents a product or service the business offers
The system SHALL define a `Service` Pydantic `BaseModel` in `booking_agent.domain.services.models` with fields: `id: str`, `name: str`, `description: str | None`, `duration_minutes: int`, `created_at: datetime`, `updated_at: datetime`. Duration SHALL be a positive integer (minutes). The model SHALL expose a `new(name, description, duration_minutes)` classmethod and a `to_orm()` method.

#### Scenario: Create service
- **WHEN** `Service.new("Haircut", "Standard haircut", 30)` is called
- **THEN** a `Service` with a unique id and `duration_minutes=30` is returned

#### Scenario: Zero or negative duration rejected
- **WHEN** `Service.new("Haircut", None, 0)` is called
- **THEN** Pydantic raises a `ValidationError`

### Requirement: ServiceDAO persists service catalog data
The system SHALL define a `ServiceDAO(@dataclass, session: AsyncSession)` in `booking_agent.domain.services.dao` with methods: `create(service) -> Service`, `get_by_id(id) -> Service | None`, `list_all() -> list[Service]`, `update(service) -> Service`, `delete(id) -> bool`.

#### Scenario: Create and list services
- **WHEN** two services are created and `list_all()` is called
- **THEN** both services are returned ordered by name

### Requirement: ServiceService manages service catalog operations
The system SHALL define a `ServiceService(@dataclass, session: AsyncSession)` in `booking_agent.domain.services.service` with methods: `create(name, description, duration_minutes) -> Service`, `get(service_id) -> Service`, `list() -> list[Service]`, `update(service_id, name, description, duration_minutes) -> Service`, `delete(service_id) -> bool`. It SHALL raise `ValueError` for not-found operations.

#### Scenario: Delete non-existent service raises ValueError
- **WHEN** `delete("nonexistent")` is called
- **THEN** `ValueError` is raised
