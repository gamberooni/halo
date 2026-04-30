## ADDED Requirements

### Requirement: BusinessClosure domain model represents a date when an outlet is closed
The `BusinessClosure` Pydantic `BaseModel` SHALL include `id: str`, `outlet_id: str`, `date: date`, `name: str`, `closure_type: ClosureType`, `notes: str | None`, `created_at: datetime`, and `updated_at: datetime`. A `new()` classmethod SHALL accept `outlet_id`, `date`, `name`, `closure_type`, and optional `notes`, auto-generating a UUID `id`. `ClosureType` SHALL be a `str` enum with values: `public_holiday`, `planned_closure`.

#### Scenario: Create a public holiday closure
- **WHEN** `BusinessClosure.new(outlet_id="outlet-1", date=date(2026, 12, 25), name="Christmas Day", closure_type=ClosureType.PUBLIC_HOLIDAY)` is called
- **THEN** a closure with `name="Christmas Day"`, `closure_type="public_holiday"`, and `outlet_id="outlet-1"` is returned

#### Scenario: Create a planned closure
- **WHEN** `BusinessClosure.new(outlet_id="outlet-1", date=date(2026, 3, 10), name="Stock Take", closure_type=ClosureType.PLANNED_CLOSURE)` is called
- **THEN** a closure with `closure_type="planned_closure"` is returned

### Requirement: business_closures table persists outlet closure records
The system SHALL add a `business_closures` table with columns `id` (TEXT PK), `outlet_id` (TEXT NOT NULL, FK → `outlets.id` ON DELETE CASCADE), `date` (DATE NOT NULL), `name` (TEXT NOT NULL), `closure_type` (TEXT NOT NULL), `notes` (TEXT, nullable), `created_at` (TIMESTAMP, server default `now()`), `updated_at` (TIMESTAMP, server default + onupdate). A unique constraint SHALL be applied on `(outlet_id, date)` — only one closure record per outlet per date.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** the `business_closures` table exists with all specified columns and the unique constraint on `(outlet_id, date)`

#### Scenario: Deleting an outlet cascades to its closures
- **WHEN** an `outlets` row is deleted
- **THEN** all corresponding `business_closures` rows are deleted automatically

#### Scenario: Second closure on same outlet+date is rejected
- **WHEN** a closure exists for `(outlet_id="outlet-1", date=2026-12-25)` and another insert is attempted for the same pair
- **THEN** an `IntegrityError` is raised at the DB level

### Requirement: BusinessClosureDAO creates, lists, and deletes closure records
`BusinessClosureDAO` SHALL be a `@dataclass` accepting `session: AsyncSession`. It SHALL implement:
- `create(closure: BusinessClosure) -> BusinessClosure` — inserts the row; raises `ValueError` on duplicate `(outlet_id, date)`
- `list_by_range(outlet_id: str, from_date: date, to_date: date) -> list[BusinessClosure]` — returns all closures for the outlet within the inclusive date range, ordered by `date`
- `get_for_date(outlet_id: str, date: date) -> BusinessClosure | None` — point lookup for a specific outlet+date
- `delete(closure_id: str) -> bool` — deletes by PK; returns `False` if not found

#### Scenario: Create closure persists row
- **WHEN** `BusinessClosureDAO.create(closure)` is called
- **THEN** the closure is retrievable via `get_for_date(closure.outlet_id, closure.date)`

#### Scenario: Duplicate outlet+date raises ValueError
- **WHEN** two closures for the same `(outlet_id, date)` are created via the DAO
- **THEN** the second call raises `ValueError`

#### Scenario: list_by_range respects date bounds
- **WHEN** closures exist on 2026-12-24, 2026-12-25, and 2027-01-01 for an outlet and `list_by_range(outlet_id, date(2026,12,24), date(2026,12,25))` is called
- **THEN** only the two December entries are returned

#### Scenario: get_for_date returns None when no closure exists
- **WHEN** `get_for_date("outlet-1", date(2026, 6, 1))` is called and no closure exists for that pair
- **THEN** `None` is returned

### Requirement: Business closure is the highest priority in availability resolution
When `check_slots(date, employee_id, outlet_id)` is called with a non-null `outlet_id`, the system SHALL first check whether a `BusinessClosure` exists for `(outlet_id, date)`. If one exists, the method SHALL return `[]` immediately without performing any further checks (no override lookup, no schedule lookup, no rule lookup).

#### Scenario: Closure blocks all availability for outlet employees
- **WHEN** a `BusinessClosure` exists for `outlet_id="outlet-1"` on `date=2026-12-25` and `check_slots(date=2026-12-25, employee_id="emp-1", outlet_id="outlet-1")` is called
- **THEN** `[]` is returned regardless of any schedules, overrides, or rules for that date

#### Scenario: Closure for a different outlet does not block
- **WHEN** a `BusinessClosure` exists for `outlet_id="outlet-1"` on `date=2026-12-25` and `check_slots(date=2026-12-25, employee_id="emp-2", outlet_id="outlet-2")` is called
- **THEN** the closure is not applied and availability proceeds through the normal resolution chain

#### Scenario: No outlet_id skips closure check
- **WHEN** `check_slots(date=2026-12-25, employee_id="emp-1")` is called without `outlet_id`
- **THEN** the closure check is skipped entirely and the existing resolution chain runs unchanged

### Requirement: Business closure CRUD API endpoints
The HTTP API SHALL expose:
- `POST /outlets/{outlet_id}/closures` — body: `ClosureCreate` (`date`, `name`, `closure_type`, optional `notes`); returns `ClosureOut` (201); returns 409 on duplicate `(outlet_id, date)`; returns 404 if outlet not found
- `GET /outlets/{outlet_id}/closures?from=DATE&to=DATE` — returns `list[ClosureOut]` for the outlet within the date range
- `DELETE /outlets/{outlet_id}/closures/{closure_id}` — returns 204 on success, 404 if not found

All endpoints SHALL require admin authentication.

#### Scenario: POST creates closure and returns 201
- **WHEN** `POST /outlets/{outlet_id}/closures` is called with a valid body
- **THEN** HTTP 201 is returned with the created `ClosureOut`

#### Scenario: POST returns 409 on duplicate outlet+date
- **WHEN** a closure already exists for the outlet on the given date and another POST is sent for the same pair
- **THEN** HTTP 409 is returned with `{"code": "CONFLICT", "message": "..."}`

#### Scenario: GET filters by date range
- **WHEN** `GET /outlets/{outlet_id}/closures?from=2026-12-01&to=2026-12-31` is called
- **THEN** only closures within December 2026 for that outlet are returned

#### Scenario: DELETE returns 204 on success
- **WHEN** `DELETE /outlets/{outlet_id}/closures/{closure_id}` is called for an existing closure
- **THEN** HTTP 204 is returned and the closure no longer exists
