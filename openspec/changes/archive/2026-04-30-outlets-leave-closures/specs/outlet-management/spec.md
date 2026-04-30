## ADDED Requirements

### Requirement: Outlet domain model represents a physical business location
The `Outlet` Pydantic `BaseModel` SHALL include `id: str`, `name: str`, `address: str | None`, `is_active: bool = True`, `created_at: datetime`, and `updated_at: datetime`. A `new()` classmethod SHALL accept `name`, optional `address`, auto-generating a UUID `id`. `name` SHALL be non-empty.

#### Scenario: Create an outlet
- **WHEN** `Outlet.new(name="Main Street", address="1 Main St")` is called
- **THEN** an outlet with `name="Main Street"`, `address="1 Main St"`, and `is_active=True` is returned with a generated `id`

#### Scenario: Empty name is rejected
- **WHEN** `Outlet.new(name="")` is called
- **THEN** a `ValueError` is raised

### Requirement: outlets table persists outlet records
The system SHALL add an `outlets` table with columns `id` (TEXT PK), `name` (TEXT NOT NULL UNIQUE), `address` (TEXT, nullable), `is_active` (BOOLEAN NOT NULL DEFAULT true), `created_at` (TIMESTAMP, server default `now()`), `updated_at` (TIMESTAMP, server default + onupdate). A unique constraint SHALL be applied on `name`.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** the `outlets` table exists with all specified columns and the unique constraint on `name`

#### Scenario: Duplicate outlet name is rejected at the DB level
- **WHEN** two outlets with the same `name` are inserted
- **THEN** an `IntegrityError` is raised

### Requirement: employee_outlets junction table assigns employees to outlets
The system SHALL add an `employee_outlets` table with `employee_id` (TEXT, FK → `employees.id` ON DELETE CASCADE) and `outlet_id` (TEXT, FK → `outlets.id` ON DELETE CASCADE), with a composite primary key `(employee_id, outlet_id)`. No timestamps are needed.

#### Scenario: Assign employee to outlet
- **WHEN** a row is inserted into `employee_outlets` for `(emp-1, outlet-1)`
- **THEN** the assignment is persisted and queryable

#### Scenario: Deleting an employee cascades to their outlet assignments
- **WHEN** an `employees` row is deleted
- **THEN** all corresponding `employee_outlets` rows are deleted automatically

#### Scenario: Deleting an outlet cascades to employee assignments
- **WHEN** an `outlets` row is deleted
- **THEN** all corresponding `employee_outlets` rows are deleted automatically

### Requirement: OutletDAO provides full CRUD and assignment management
`OutletDAO` SHALL be a `@dataclass` accepting `session: AsyncSession`. It SHALL implement:
- `create(outlet: Outlet) -> Outlet` — inserts the outlet row; raises `ValueError` on duplicate `name`
- `list_all(include_inactive: bool = False) -> list[Outlet]` — returns all active outlets (or all if `include_inactive=True`), ordered by `name`
- `get(outlet_id: str) -> Outlet | None` — returns the outlet by PK or `None`
- `update(outlet_id: str, name: str | None = None, address: str | None = None, is_active: bool | None = None) -> Outlet` — partial update; raises `ValueError` if not found
- `assign_employee(outlet_id: str, employee_id: str) -> None` — inserts junction row; no-op if already assigned
- `unassign_employee(outlet_id: str, employee_id: str) -> bool` — deletes junction row; returns `False` if not found
- `list_employee_ids(outlet_id: str) -> list[str]` — returns IDs of all employees assigned to the outlet

#### Scenario: Create outlet persists row
- **WHEN** `OutletDAO.create(outlet)` is called
- **THEN** the outlet is retrievable via `get(outlet.id)`

#### Scenario: Duplicate name raises ValueError
- **WHEN** two outlets with the same `name` are created via the DAO
- **THEN** the second call raises `ValueError`

#### Scenario: list_all excludes inactive by default
- **WHEN** one active and one inactive outlet exist and `list_all()` is called with default args
- **THEN** only the active outlet is returned

#### Scenario: assign_employee is idempotent
- **WHEN** `assign_employee(outlet_id, employee_id)` is called twice for the same pair
- **THEN** no error is raised and only one junction row exists

#### Scenario: unassign_employee returns False for unknown pair
- **WHEN** `unassign_employee("outlet-1", "emp-nonexistent")` is called and no assignment exists
- **THEN** `False` is returned and no exception is raised

### Requirement: Outlet CRUD and assignment API endpoints
The HTTP API SHALL expose:
- `POST /outlets` — body: `OutletCreate` (`name`, optional `address`); returns `OutletOut` (201); returns 409 on duplicate name
- `GET /outlets?include_inactive=false` — returns `list[OutletOut]`
- `GET /outlets/{outlet_id}` — returns `OutletOut`; 404 if not found
- `PATCH /outlets/{outlet_id}` — body: `OutletUpdate` (all fields optional); returns updated `OutletOut`; 404 if not found
- `POST /outlets/{outlet_id}/employees/{employee_id}` — assigns employee to outlet; returns 204; 404 if outlet or employee not found
- `DELETE /outlets/{outlet_id}/employees/{employee_id}` — unassigns employee; returns 204 on success, 404 if assignment not found

All endpoints SHALL require admin authentication.

#### Scenario: POST creates outlet and returns 201
- **WHEN** `POST /outlets` is called with `{"name": "City Branch"}`
- **THEN** HTTP 201 is returned with the created outlet

#### Scenario: Duplicate name returns 409
- **WHEN** `POST /outlets` is called twice with the same `name`
- **THEN** HTTP 409 is returned with `{"code": "CONFLICT", "message": "..."}`

#### Scenario: GET list excludes inactive outlets by default
- **WHEN** `GET /outlets` is called
- **THEN** only outlets with `is_active=true` are returned

#### Scenario: PATCH deactivates an outlet
- **WHEN** `PATCH /outlets/{id}` is called with `{"is_active": false}`
- **THEN** the outlet's `is_active` field is set to `false`

#### Scenario: Employee assignment returns 204
- **WHEN** `POST /outlets/{outlet_id}/employees/{employee_id}` is called for a valid pair
- **THEN** HTTP 204 is returned and the employee is listed in the outlet's employee IDs
