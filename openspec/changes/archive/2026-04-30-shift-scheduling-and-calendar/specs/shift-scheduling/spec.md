## ADDED Requirements

### Requirement: EmployeeSchedule domain model represents a concrete dated work block
The `EmployeeSchedule` Pydantic `BaseModel` SHALL include `id: str`, `employee_id: str`, `date: date`, `start_time: str` (format `"HH:MM"`), `end_time: str` (format `"HH:MM"`), `service_ids: list[str]`, `notes: str | None`, `created_at: datetime`, and `updated_at: datetime`. A `new()` classmethod SHALL accept `employee_id`, `date`, `start_time`, `end_time`, and optional `service_ids` and `notes`, auto-generating a UUID `id`. `end_time` SHALL be strictly greater than `start_time`.

#### Scenario: Create a schedule entry
- **WHEN** `EmployeeSchedule.new(employee_id="emp-1", date=date(2026, 6, 1), start_time="09:00", end_time="17:00")` is called
- **THEN** a schedule with `employee_id="emp-1"`, `date=date(2026, 6, 1)`, `start_time="09:00"`, `end_time="17:00"`, and `service_ids=[]` is returned

#### Scenario: Create a schedule entry scoped to specific services
- **WHEN** `EmployeeSchedule.new(employee_id="emp-1", date=date(2026, 6, 1), start_time="10:00", end_time="14:00", service_ids=["svc-a"])` is called
- **THEN** the resulting schedule has `service_ids=["svc-a"]`

### Requirement: employee_schedules table persists concrete schedule entries
The system SHALL add an `employee_schedules` table with columns `id` (TEXT PK), `employee_id` (TEXT NOT NULL, FK → `employees.id` `ON DELETE CASCADE`), `date` (DATE NOT NULL), `start_time` (TEXT NOT NULL), `end_time` (TEXT NOT NULL), `notes` (TEXT, nullable), `created_at` (TIMESTAMP, server default `now()`), `updated_at` (TIMESTAMP, server default + onupdate). A unique constraint SHALL be applied on `(employee_id, date, start_time, end_time)`.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** the `employee_schedules` table exists with all specified columns, the unique constraint, and the cascade FK to `employees`

#### Scenario: Deleting an employee cascades to their schedules
- **WHEN** an `employees` row is deleted
- **THEN** all `employee_schedules` rows for that employee are deleted automatically

### Requirement: employee_schedule_services junction table scopes entries to services
The system SHALL add an `employee_schedule_services` table with `schedule_id` (TEXT, FK → `employee_schedules.id` `ON DELETE CASCADE`) and `service_id` (TEXT, FK → `services.id` `ON DELETE CASCADE`), with a composite primary key `(schedule_id, service_id)`. No timestamps are needed.

#### Scenario: Deleting a schedule cascades to its service associations
- **WHEN** an `employee_schedules` row is deleted
- **THEN** all corresponding `employee_schedule_services` rows are deleted automatically

#### Scenario: Deleting a service cascades to its schedule associations
- **WHEN** a `services` row is deleted
- **THEN** all `employee_schedule_services` rows referencing that service are deleted automatically

### Requirement: EmployeeScheduleDAO creates, lists, and deletes schedule entries
`EmployeeScheduleDAO` SHALL be a `@dataclass` accepting `session: AsyncSession`. It SHALL implement:
- `create(schedule: EmployeeSchedule) -> EmployeeSchedule` — inserts the schedule row and junction rows in one transaction; raises `ValueError` on duplicate `(employee_id, date, start_time, end_time)`
- `list_by_range(from_date: date, to_date: date, employee_id: str | None = None) -> list[EmployeeSchedule]` — returns all entries within the inclusive date range, optionally filtered by employee, ordered by `(date, start_time)`; eagerly loads `service_ids`
- `delete(schedule_id: str) -> bool` — deletes by PK; returns `False` if not found

#### Scenario: Create a schedule entry persists row and service junction
- **WHEN** `EmployeeScheduleDAO.create(schedule)` is called with `schedule.service_ids = ["svc-1"]`
- **THEN** one `employee_schedules` row and one `employee_schedule_services` row exist in the DB

#### Scenario: Duplicate schedule raises ValueError
- **WHEN** `create()` is called twice with the same `(employee_id, date, start_time, end_time)`
- **THEN** the second call raises `ValueError`

#### Scenario: list_by_range returns only entries in the date window
- **WHEN** three entries exist for dates 2026-06-01, 2026-06-05, and 2026-06-10 and `list_by_range(date(2026,6,1), date(2026,6,7))` is called
- **THEN** only the entries for 2026-06-01 and 2026-06-05 are returned

#### Scenario: list_by_range filters by employee_id
- **WHEN** entries exist for employee A and employee B on the same date and `list_by_range(..., employee_id="emp-A")` is called
- **THEN** only employee A's entries are returned

#### Scenario: delete returns False for unknown id
- **WHEN** `delete("nonexistent-id")` is called
- **THEN** `False` is returned and no exception is raised

### Requirement: AvailabilityService exposes schedule management methods
`AvailabilityService` SHALL expose:
- `add_schedule(employee_id, date, start_time, end_time, service_ids=None, notes=None) -> EmployeeSchedule`
- `list_schedules(from_date, to_date, employee_id=None) -> list[EmployeeSchedule]`
- `delete_schedule(schedule_id) -> bool`

Each method delegates to `EmployeeScheduleDAO` within the same session.

#### Scenario: Add schedule via service layer
- **WHEN** `AvailabilityService.add_schedule(employee_id="emp-1", date=date(2026, 6, 2), start_time="09:00", end_time="17:00")` is called
- **THEN** an `EmployeeSchedule` with the given fields is returned and persisted

### Requirement: Schedule CRUD API endpoints
The HTTP API SHALL expose:
- `POST /availability/schedules` — body: `ScheduleCreate` (`employee_id`, `date`, `start_time`, `end_time`, `service_ids`, `notes`); returns `ScheduleOut` (201); returns 409 on duplicate
- `GET /availability/schedules?from=DATE&to=DATE&employee_id=OPTIONAL` — returns `list[ScheduleOut]`
- `DELETE /availability/schedules/{schedule_id}` — returns 204 on success, 404 if not found

All endpoints SHALL require admin authentication.

#### Scenario: POST creates schedule and returns 201
- **WHEN** `POST /availability/schedules` is called with a valid body
- **THEN** HTTP 201 is returned with the created `ScheduleOut`

#### Scenario: POST returns 409 on duplicate
- **WHEN** `POST /availability/schedules` is called with the same `(employee_id, date, start_time, end_time)` twice
- **THEN** HTTP 409 is returned with `{"code": "CONFLICT", "message": "..."}`

#### Scenario: GET filters by date range
- **WHEN** `GET /availability/schedules?from=2026-06-01&to=2026-06-07` is called
- **THEN** only entries within that range are returned

#### Scenario: DELETE returns 204 on success
- **WHEN** `DELETE /availability/schedules/{id}` is called for an existing entry
- **THEN** HTTP 204 is returned and the entry no longer exists

#### Scenario: DELETE returns 404 for unknown id
- **WHEN** `DELETE /availability/schedules/nonexistent` is called
- **THEN** HTTP 404 is returned with `{"code": "NOT_FOUND", "message": "..."}`
