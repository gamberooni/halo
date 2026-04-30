## ADDED Requirements

### Requirement: AvailabilityOverride domain model represents a one-off exception
The `AvailabilityOverride` Pydantic `BaseModel` SHALL include `id: str`, `employee_id: str`, `date: date`, `is_day_off: bool`, `start_time: str | None` (format `"HH:MM"`, required when `is_day_off=False`), `end_time: str | None` (format `"HH:MM"`, required when `is_day_off=False`), `notes: str | None`, `created_at: datetime`, and `updated_at: datetime`. A `new()` classmethod SHALL auto-generate a UUID `id`. When `is_day_off=False`, both `start_time` and `end_time` SHALL be present and `end_time` SHALL be strictly greater than `start_time`.

#### Scenario: Create a full-day-off override
- **WHEN** `AvailabilityOverride.new(employee_id="emp-1", date=date(2026, 6, 3), is_day_off=True)` is called
- **THEN** an override with `is_day_off=True`, `start_time=None`, and `end_time=None` is returned

#### Scenario: Create a partial-window override
- **WHEN** `AvailabilityOverride.new(employee_id="emp-1", date=date(2026, 6, 4), is_day_off=False, start_time="13:00", end_time="17:00")` is called
- **THEN** an override with `is_day_off=False`, `start_time="13:00"`, `end_time="17:00"` is returned

#### Scenario: Partial override without times is rejected
- **WHEN** `AvailabilityOverride.new(employee_id="emp-1", date=date(2026, 6, 4), is_day_off=False)` is called with no time fields
- **THEN** a `ValueError` is raised

### Requirement: availability_overrides table persists one-off exceptions
The system SHALL add an `availability_overrides` table with columns `id` (TEXT PK), `employee_id` (TEXT NOT NULL, FK → `employees.id` `ON DELETE CASCADE`), `date` (DATE NOT NULL), `is_day_off` (BOOLEAN NOT NULL, server default `false`), `start_time` (TEXT, nullable), `end_time` (TEXT, nullable), `notes` (TEXT, nullable), `created_at` (TIMESTAMP, server default `now()`), `updated_at` (TIMESTAMP, server default + onupdate). A unique constraint SHALL be applied on `(employee_id, date)` — only one override per employee per date is permitted.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** the `availability_overrides` table exists with all specified columns, the unique constraint on `(employee_id, date)`, and the cascade FK to `employees`

#### Scenario: Deleting an employee cascades to their overrides
- **WHEN** an `employees` row is deleted
- **THEN** all `availability_overrides` rows for that employee are deleted automatically

#### Scenario: Second override on same employee+date is rejected
- **WHEN** an override exists for `(employee_id="emp-1", date=2026-06-03)` and another insert is attempted for the same pair
- **THEN** `ValueError` is raised

### Requirement: AvailabilityOverrideDAO creates, lists, and deletes overrides
`AvailabilityOverrideDAO` SHALL be a `@dataclass` accepting `session: AsyncSession`. It SHALL implement:
- `create(override: AvailabilityOverride) -> AvailabilityOverride` — inserts the row; raises `ValueError` on duplicate `(employee_id, date)`
- `list_by_range(from_date: date, to_date: date, employee_id: str | None = None) -> list[AvailabilityOverride]` — returns all overrides within the inclusive date range, optionally filtered by employee, ordered by `(date, employee_id)`
- `get_for_date(employee_id: str, date: date) -> AvailabilityOverride | None` — returns the override for a specific employee+date or `None`
- `delete(override_id: str) -> bool` — deletes by PK; returns `False` if not found

#### Scenario: Create a day-off override persists correctly
- **WHEN** `AvailabilityOverrideDAO.create(override)` is called with `is_day_off=True`
- **THEN** one row exists in `availability_overrides` with `is_day_off=True` and `start_time=None`

#### Scenario: get_for_date returns None when no override exists
- **WHEN** `get_for_date("emp-1", date(2026, 6, 1))` is called and no override exists for that pair
- **THEN** `None` is returned

#### Scenario: list_by_range respects date bounds
- **WHEN** overrides exist on 2026-06-01, 2026-06-05, and 2026-06-10 and `list_by_range(date(2026,6,1), date(2026,6,5))` is called
- **THEN** only the entries for 2026-06-01 and 2026-06-05 are returned

### Requirement: AvailabilityService exposes override management methods
`AvailabilityService` SHALL expose:
- `add_override(employee_id, date, is_day_off, start_time=None, end_time=None, notes=None) -> AvailabilityOverride`
- `list_overrides(from_date, to_date, employee_id=None) -> list[AvailabilityOverride]`
- `delete_override(override_id) -> bool`

Each method delegates to `AvailabilityOverrideDAO` within the same session.

#### Scenario: Add day-off override via service layer
- **WHEN** `AvailabilityService.add_override(employee_id="emp-1", date=date(2026, 6, 3), is_day_off=True)` is called
- **THEN** an `AvailabilityOverride` with `is_day_off=True` is returned and persisted

### Requirement: Override CRUD API endpoints
The HTTP API SHALL expose:
- `POST /availability/overrides` — body: `OverrideCreate` (`employee_id`, `date`, `is_day_off`, optional `start_time`, `end_time`, `notes`); returns `OverrideOut` (201); returns 409 on duplicate employee+date; returns 422 if `is_day_off=False` and times are missing
- `GET /availability/overrides?from=DATE&to=DATE&employee_id=OPTIONAL` — returns `list[OverrideOut]`
- `DELETE /availability/overrides/{override_id}` — returns 204 on success, 404 if not found

All endpoints SHALL require admin authentication.

#### Scenario: POST creates override and returns 201
- **WHEN** `POST /availability/overrides` is called with a valid body
- **THEN** HTTP 201 is returned with the created `OverrideOut`

#### Scenario: POST returns 409 on duplicate employee+date
- **WHEN** an override already exists for `(employee_id, date)` and a second POST is sent for the same pair
- **THEN** HTTP 409 is returned with `{"code": "CONFLICT", "message": "..."}`

#### Scenario: POST returns 422 for partial override without times
- **WHEN** `POST /availability/overrides` is called with `is_day_off=false` and no `start_time`/`end_time`
- **THEN** HTTP 422 is returned

#### Scenario: DELETE returns 204 on success
- **WHEN** `DELETE /availability/overrides/{id}` is called for an existing override
- **THEN** HTTP 204 is returned and the override no longer exists
