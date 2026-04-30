## ADDED Requirements

### Requirement: EmployeeLeave domain model represents a typed multi-day absence
The `EmployeeLeave` Pydantic `BaseModel` SHALL include `id: str`, `employee_id: str`, `from_date: date`, `to_date: date` (inclusive), `leave_type: LeaveType`, `notes: str | None`, `created_at: datetime`, and `updated_at: datetime`. A `new()` classmethod SHALL accept `employee_id`, `from_date`, `to_date`, `leave_type`, and optional `notes`, auto-generating a UUID `id`. `to_date` SHALL be greater than or equal to `from_date`; a `ValueError` SHALL be raised otherwise. `LeaveType` SHALL be a `str` enum with values: `annual_leave`, `sick_leave`, `maternity_leave`, `paternity_leave`, `emergency_leave`, `other`.

#### Scenario: Create a single-day sick leave
- **WHEN** `EmployeeLeave.new(employee_id="emp-1", from_date=date(2026, 6, 5), to_date=date(2026, 6, 5), leave_type=LeaveType.SICK_LEAVE)` is called
- **THEN** a leave record with `from_date == to_date == date(2026, 6, 5)` and `leave_type="sick_leave"` is returned

#### Scenario: Create a multi-day annual leave
- **WHEN** `EmployeeLeave.new(employee_id="emp-1", from_date=date(2026, 8, 1), to_date=date(2026, 8, 14), leave_type=LeaveType.ANNUAL_LEAVE)` is called
- **THEN** a leave record spanning 14 days is returned

#### Scenario: to_date before from_date raises ValueError
- **WHEN** `EmployeeLeave.new(employee_id="emp-1", from_date=date(2026, 6, 10), to_date=date(2026, 6, 9), leave_type=LeaveType.OTHER)` is called
- **THEN** a `ValueError` is raised

### Requirement: employee_leaves table persists leave records
The system SHALL add an `employee_leaves` table with columns `id` (TEXT PK), `employee_id` (TEXT NOT NULL, FK → `employees.id` ON DELETE CASCADE), `from_date` (DATE NOT NULL), `to_date` (DATE NOT NULL), `leave_type` (TEXT NOT NULL), `notes` (TEXT, nullable), `created_at` (TIMESTAMP, server default `now()`), `updated_at` (TIMESTAMP, server default + onupdate). A `CHECK (to_date >= from_date)` constraint SHALL be applied. No unique constraint on `(employee_id, date range)` at the DB level; overlap detection is enforced in the DAO.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** the `employee_leaves` table exists with all specified columns and the `CHECK (to_date >= from_date)` constraint

#### Scenario: Deleting an employee cascades to their leave records
- **WHEN** an `employees` row is deleted
- **THEN** all corresponding `employee_leaves` rows are deleted automatically

### Requirement: EmployeeLeaveDAO creates, lists, and deletes leave records with overlap detection
`EmployeeLeaveDAO` SHALL be a `@dataclass` accepting `session: AsyncSession`. It SHALL implement:
- `create(leave: EmployeeLeave) -> EmployeeLeave` — inserts the row; raises `ValueError` if any existing leave record for the same employee has a date range that overlaps `[from_date, to_date]` (overlap condition: `existing.from_date <= leave.to_date AND existing.to_date >= leave.from_date`)
- `list_by_employee(employee_id: str, from_date: date | None = None, to_date: date | None = None) -> list[EmployeeLeave]` — returns leave records for the employee, optionally filtered to those that overlap the given date window, ordered by `from_date`
- `list_by_range(from_date: date, to_date: date, employee_id: str | None = None) -> list[EmployeeLeave]` — returns all leave records that overlap the date range, optionally filtered by employee; ordered by `(from_date, employee_id)`
- `is_on_leave(employee_id: str, date: date) -> bool` — returns `True` if any leave record for the employee covers the given date (`from_date <= date <= to_date`)
- `delete(leave_id: str) -> bool` — deletes by PK; returns `False` if not found

#### Scenario: Create leave persists row
- **WHEN** `EmployeeLeaveDAO.create(leave)` is called with a valid leave record
- **THEN** `is_on_leave(leave.employee_id, leave.from_date)` returns `True`

#### Scenario: Overlapping leave raises ValueError
- **WHEN** a leave exists for `emp-1` from 2026-08-01 to 2026-08-14 and another create is attempted from 2026-08-10 to 2026-08-20
- **THEN** `ValueError` is raised because the ranges overlap

#### Scenario: Adjacent leave records are allowed
- **WHEN** a leave exists for `emp-1` from 2026-08-01 to 2026-08-07 and a new leave from 2026-08-08 to 2026-08-14 is created
- **THEN** the second leave is created successfully (ranges are adjacent, not overlapping)

#### Scenario: is_on_leave returns False when not on leave
- **WHEN** `is_on_leave("emp-1", date(2026, 9, 1))` is called and no leave covers that date
- **THEN** `False` is returned

#### Scenario: list_by_range returns overlapping records
- **WHEN** a leave exists for `emp-1` from 2026-07-28 to 2026-08-05 and `list_by_range(date(2026,8,1), date(2026,8,31))` is called
- **THEN** the leave is included because its range overlaps the query window

#### Scenario: delete returns False for unknown id
- **WHEN** `delete("nonexistent-id")` is called
- **THEN** `False` is returned and no exception is raised

### Requirement: Employee leave blocks availability above per-date overrides
When `check_slots(date, employee_id)` is called (with or without `outlet_id`), the system SHALL check whether the employee has a leave record covering the date (`from_date <= date <= to_date`). If leave exists, the method SHALL return `[]` immediately. This check occurs after the business closure check and before the existing override → schedule → rule chain.

#### Scenario: Employee on leave has no availability
- **WHEN** `emp-1` has a leave record from 2026-08-01 to 2026-08-14 and `check_slots(date=2026-08-05, employee_id="emp-1")` is called
- **THEN** `[]` is returned regardless of any schedules, overrides, or rules

#### Scenario: Leave for a different employee does not block
- **WHEN** `emp-1` has a leave record covering 2026-08-05 and `check_slots(date=2026-08-05, employee_id="emp-2")` is called
- **THEN** the leave check passes for `emp-2` and the existing resolution chain runs

#### Scenario: No employee_id skips leave check
- **WHEN** `check_slots(date=2026-08-05)` is called without `employee_id`
- **THEN** the leave check is skipped and the global rules fallback runs unchanged

### Requirement: Employee leave CRUD API endpoints
The HTTP API SHALL expose:
- `POST /employees/{employee_id}/leave` — body: `LeaveCreate` (`from_date`, `to_date`, `leave_type`, optional `notes`); returns `LeaveOut` (201); returns 409 if the new range overlaps existing leave; returns 404 if employee not found
- `GET /employees/{employee_id}/leave` — returns `list[LeaveOut]` for the employee, ordered by `from_date`
- `DELETE /employees/{employee_id}/leave/{leave_id}` — returns 204 on success, 404 if not found
- `GET /leave?from=DATE&to=DATE&employee_id=OPTIONAL` — admin-wide listing of all leave records overlapping the date range, optionally filtered by employee

All endpoints SHALL require admin authentication.

#### Scenario: POST creates leave and returns 201
- **WHEN** `POST /employees/{employee_id}/leave` is called with a valid body
- **THEN** HTTP 201 is returned with the created `LeaveOut`

#### Scenario: POST returns 409 on overlapping leave
- **WHEN** `emp-1` already has leave from 2026-08-01 to 2026-08-14 and a new POST is sent for 2026-08-10 to 2026-08-20
- **THEN** HTTP 409 is returned with `{"code": "CONFLICT", "message": "..."}`

#### Scenario: POST returns 422 for invalid date range
- **WHEN** `POST /employees/{employee_id}/leave` is called with `from_date > to_date`
- **THEN** HTTP 422 is returned

#### Scenario: GET returns employee leave ordered by from_date
- **WHEN** `GET /employees/{employee_id}/leave` is called
- **THEN** all leave records for the employee are returned ordered by `from_date` ascending

#### Scenario: Admin-wide GET filters by date range
- **WHEN** `GET /leave?from=2026-08-01&to=2026-08-31` is called
- **THEN** only leave records that overlap August 2026 are returned
