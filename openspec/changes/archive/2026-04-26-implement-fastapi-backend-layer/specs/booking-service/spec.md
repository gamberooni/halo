## ADDED Requirements

### Requirement: AppointmentService encapsulates appointment business logic for the HTTP layer
The system SHALL define an `AppointmentService` dataclass in `booking_agent.domain.appointments.service` that accepts a `session: AsyncSession`. It SHALL expose methods: `create(title, start_time, end_time, description, dry_run) -> Appointment | ConflictError`, `cancel(appointment_id, dry_run) -> Appointment`, and `list(start, end) -> list[Appointment]`. The service SHALL construct `AppointmentDAO(self.session)` internally to access persistence.

#### Scenario: Create delegates to AppointmentDAO
- **WHEN** `AppointmentService.create()` is called with valid data and `dry_run=False`
- **THEN** it constructs an `AppointmentDAO`, checks for conflicts, persists via `dao.create()`, and returns the resulting `Appointment`

#### Scenario: Create returns ConflictError on overlap
- **WHEN** `AppointmentService.create()` is called and a confirmed appointment overlaps the requested time range
- **THEN** a `ConflictError` is returned to the caller (not raised)

#### Scenario: Cancel raises ValueError for missing appointment
- **WHEN** `AppointmentService.cancel()` is called with an id that does not exist
- **THEN** a `ValueError` is raised with a message identifying the appointment

#### Scenario: Dry-run create returns preview without persisting
- **WHEN** `AppointmentService.create()` is called with `dry_run=True`
- **THEN** the conflict check runs normally but no `dao.create()` call is made; the preview `Appointment` is returned without a database write

### Requirement: AvailabilityService encapsulates availability business logic for the HTTP layer
The system SHALL define an `AvailabilityService` dataclass in `booking_agent.domain.availability.service` that accepts a `session: AsyncSession`. It SHALL expose methods: `check_slots(date: datetime) -> list[TimeSlot]`, `list_rules() -> list[AvailabilityRule]`, `add_rule(day_of_week, start_time, end_time) -> AvailabilityRule`, and `delete_rule(rule_id) -> bool`. The service SHALL construct `AppointmentDAO` and `AvailabilityRuleDAO` from `self.session` internally.

#### Scenario: check_slots returns free windows
- **WHEN** `AvailabilityService.check_slots()` is called for a given date
- **THEN** it queries confirmed appointments and availability rules via DAOs, computes free time windows, and returns a list of `TimeSlot` objects

#### Scenario: delete_rule returns False for missing rule
- **WHEN** `AvailabilityService.delete_rule()` is called with an id that does not exist
- **THEN** it returns `False`

### Requirement: Services do not import FastAPI or raise HTTPException
Service classes SHALL only depend on domain models, DAO classes, and infrastructure. They SHALL NOT import `fastapi` or raise `HTTPException`. All HTTP error translation is the responsibility of route handlers.

#### Scenario: Service raises domain exception, not HTTP exception
- **WHEN** `AppointmentService.cancel()` cannot find an appointment
- **THEN** it raises `ValueError`, not `HTTPException`

### Requirement: HTTP route services are instantiated via FastAPI dependency injection
The system SHALL provide FastAPI `Depends` functions in `booking_agent.api.deps` that construct `AppointmentService` and `AvailabilityService` with a fresh `AsyncSession` per request sourced from `booking_agent.infrastructure.database.Database`. Route handlers SHALL receive service instances via `Depends`.

#### Scenario: Service constructed per request
- **WHEN** a route handler declares `service: AppointmentService = Depends(get_booking_service)`
- **THEN** FastAPI constructs an `AppointmentService` with a fresh async session for each request and disposes the session when the response is sent
