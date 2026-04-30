## 1. Database Migration

- [x] 1.1 Generate Alembic revision `add_outlets_employee_leaves_business_closures` with `outlets` table (`id` PK, `name` TEXT NOT NULL UNIQUE, `address` nullable, `is_active` BOOLEAN DEFAULT true, `created_at`, `updated_at`)
- [x] 1.2 Add `employee_outlets` junction table to same migration (`employee_id` FK→employees CASCADE, `outlet_id` FK→outlets CASCADE, composite PK)
- [x] 1.3 Add `business_closures` table to same migration (`id` PK, `outlet_id` FK→outlets CASCADE, `date` DATE NOT NULL, `name` TEXT NOT NULL, `closure_type` TEXT NOT NULL, `notes` nullable, `created_at`, `updated_at`; UNIQUE on `(outlet_id, date)`)
- [x] 1.4 Add `employee_leaves` table to same migration (`id` PK, `employee_id` FK→employees CASCADE, `from_date` DATE NOT NULL, `to_date` DATE NOT NULL, `leave_type` TEXT NOT NULL, `notes` nullable, `created_at`, `updated_at`; CHECK `to_date >= from_date`)
- [x] 1.5 Run `uv run alembic upgrade head` and verify all four tables exist with correct constraints
- [x] 1.6 Run `make test-db-migrate` to apply the migration to the test DB
- [x] 1.7 Add `outlets, employee_outlets, business_closures, employee_leaves` to `_ALL_TABLES` in `tests/conftest.py`
- [x] 1.8 Add the same four table names to `ALL_TABLES` in `tests/integration/conftest.py`

## 2. ORM Models

- [x] 2.1 Add `OutletORM` to `src/booking_agent/infrastructure/orm.py` with all columns and UNIQUE constraint on `name`
- [x] 2.2 Add `EmployeeOutletORM` junction model to `orm.py` (composite PK, both cascade FKs)
- [x] 2.3 Add `BusinessClosureORM` to `orm.py` with all columns, cascade FK to outlets, UNIQUE on `(outlet_id, date)`
- [x] 2.4 Add `EmployeeLeaveORM` to `orm.py` with all columns, cascade FK to employees, CHECK constraint

## 3. Domain Models

- [x] 3.1 Create `src/booking_agent/domain/outlets/models.py` with `Outlet(BaseModel)` — all fields, `new()` classmethod validating non-empty name, `to_orm()`
- [x] 3.2 Create `src/booking_agent/domain/closures/models.py` with `ClosureType(str, Enum)` and `BusinessClosure(BaseModel)` — all fields, `new()` classmethod, `to_orm()`
- [x] 3.3 Create `src/booking_agent/domain/leaves/models.py` with `LeaveType(str, Enum)` and `EmployeeLeave(BaseModel)` — all fields, `new()` classmethod validating `to_date >= from_date`, `to_orm()`

## 4. DAOs

- [x] 4.1 Create `src/booking_agent/domain/outlets/dao.py` with `OutletDAO` — `create()` catching IntegrityError→ValueError on duplicate name; `list_all(include_inactive)` ordered by name; `get()`; `update()` partial patch; `assign_employee()` using INSERT … ON CONFLICT DO NOTHING; `unassign_employee()` returning bool; `list_employee_ids()`
- [x] 4.2 Create `src/booking_agent/domain/closures/dao.py` with `BusinessClosureDAO` — `create()` catching IntegrityError→ValueError on duplicate `(outlet_id, date)`; `list_by_range()` ordered by date; `get_for_date()`; `delete()` returning bool
- [x] 4.3 Create `src/booking_agent/domain/leaves/dao.py` with `EmployeeLeaveDAO` — `create()` with pre-insert overlap SELECT raising ValueError; `list_by_employee()` with optional date window filter; `list_by_range()` using overlap semantics (`from_date <= to_date AND to_date >= from_date`); `is_on_leave()` point check; `delete()` returning bool

## 5. Domain Services

- [x] 5.1 Create `src/booking_agent/domain/outlets/service.py` with `OutletService` delegating to `OutletDAO` for CRUD and assignment; validate outlet and employee existence in `assign_employee` / `unassign_employee`
- [x] 5.2 Create `src/booking_agent/domain/closures/service.py` with `BusinessClosureService` delegating to `BusinessClosureDAO`; validate outlet existence in `add_closure`
- [x] 5.3 Create `src/booking_agent/domain/leaves/service.py` with `EmployeeLeaveService` delegating to `EmployeeLeaveDAO`; validate employee existence in `add_leave`

## 6. AvailabilityService Updates

- [x] 6.1 Add `_closure_dao: BusinessClosureDAO` and `_leave_dao: EmployeeLeaveDAO` to `AvailabilityService.__post_init__` in `src/booking_agent/domain/availability/service.py`
- [x] 6.2 Update `check_slots()` signature to accept `outlet_id: str | None = None`; prepend closure check (if `outlet_id` and closure found → return []) before the existing employee leave check
- [x] 6.3 Add employee leave check to `check_slots()` after closure check: if `employee_id` and `_leave_dao.is_on_leave(employee_id, date.date())` → return []
- [x] 6.4 Update `CalendarBlockType` and `CalendarBlock` in `src/booking_agent/domain/availability/models.py` to add `"leave"` and `"closure"` to the Literal type and `leave_id: str | None = None`, `closure_id: str | None = None` fields
- [x] 6.5 Update `list_calendar_blocks()` signature to accept `outlet_id: str | None = None`; add bulk prefetch of closures and leave records for the range; expand leave records into a per-date map; apply closure → leave priority before the existing override → schedule → rule chain

## 7. API Models

- [x] 7.1 Create `src/booking_agent/api/models/outlets.py` with `OutletCreate`, `OutletUpdate`, `OutletOut` (with `from_domain()`)
- [x] 7.2 Create `src/booking_agent/api/models/closures.py` with `ClosureCreate`, `ClosureOut` (with `from_domain()`); `@model_validator` on `ClosureCreate` validating closure_type is a valid enum value
- [x] 7.3 Create `src/booking_agent/api/models/leaves.py` with `LeaveCreate`, `LeaveOut` (with `from_domain()`); `@model_validator` on `LeaveCreate` validating `to_date >= from_date`
- [x] 7.4 Add `leave_id: str | None` and `closure_id: str | None` to `CalendarBlockOut` in `src/booking_agent/api/models/availability.py`; update `from_domain()` to populate them; update `CalendarBlockOut.type` Literal to include `"leave"` and `"closure"`
- [x] 7.5 Add optional `outlet_id: str | None` query param to `get_calendar` route in `src/booking_agent/api/routes/availability.py`; forward to `service.list_calendar_blocks()`

## 8. API Routes

- [x] 8.1 Create `src/booking_agent/api/routes/outlets.py` with `POST /outlets`, `GET /outlets`, `GET /outlets/{id}`, `PATCH /outlets/{id}`; all require admin auth; map ValueError→409, missing→404
- [x] 8.2 Add `POST /outlets/{outlet_id}/employees/{employee_id}` and `DELETE /outlets/{outlet_id}/employees/{employee_id}` to the outlets router; return 204 on success; 404 if outlet or employee not found
- [x] 8.3 Add `POST /outlets/{outlet_id}/closures`, `GET /outlets/{outlet_id}/closures?from=DATE&to=DATE`, `DELETE /outlets/{outlet_id}/closures/{closure_id}` to the outlets router; 201/200/204; map ValueError→409, missing→404
- [x] 8.4 Add `POST /employees/{employee_id}/leave`, `GET /employees/{employee_id}/leave`, `DELETE /employees/{employee_id}/leave/{leave_id}` to `src/booking_agent/api/routes/employees.py`; 201/200/204; map ValueError→409, missing→404
- [x] 8.5 Create `src/booking_agent/api/routes/leave.py` with `GET /leave?from=DATE&to=DATE&employee_id=OPTIONAL` for admin-wide leave listing; require admin auth
- [x] 8.6 Register `outlets.router` and `leave.router` in `src/booking_agent/api/app.py`
- [x] 8.7 Add `get_outlet_service`, `get_closure_service`, `get_leave_service` factory functions to `src/booking_agent/api/deps.py`

## 9. Tests — Unit

- [x] 9.1 Add unit tests for `Outlet.new()` — empty name raises ValueError
- [x] 9.2 Add unit tests for `BusinessClosure.new()` — valid construction for each `ClosureType`
- [x] 9.3 Add unit tests for `EmployeeLeave.new()` — to_date < from_date raises ValueError; single-day and multi-day valid cases
- [x] 9.4 Add unit tests for `check_slots()` resolution with mocked DAOs: closure blocks before leave; leave blocks before override; no outlet_id skips closure check; no employee_id skips leave check

## 10. Tests — Integration (DAO)

- [x] 10.1 Add `OutletDAO` integration tests: create + get; duplicate name raises ValueError; list_all excludes inactive by default; assign_employee idempotent; unassign returns False for unknown; list_employee_ids
- [x] 10.2 Add `BusinessClosureDAO` integration tests: create + get_for_date; duplicate outlet+date raises ValueError; list_by_range respects bounds; delete returns False for unknown
- [x] 10.3 Add `EmployeeLeaveDAO` integration tests: create + is_on_leave; overlapping leave raises ValueError; adjacent leave allowed; list_by_range overlap semantics; delete returns False for unknown

## 11. Tests — Integration (API)

- [x] 11.1 Add API tests for `POST/GET/PATCH /outlets` — 201, 409 on duplicate name, 404 on missing, 200 list excludes inactive
- [x] 11.2 Add API tests for employee assignment: `POST/DELETE /outlets/{id}/employees/{employee_id}` — 204 on success, 404 on missing outlet or employee
- [x] 11.3 Add API tests for `POST/GET/DELETE /outlets/{id}/closures` — 201, 409 on duplicate date, 200 date-range filter, 204 delete
- [x] 11.4 Add API tests for `POST/GET/DELETE /employees/{id}/leave` — 201, 409 on overlap, 422 on invalid date range, 200 list, 204 delete
- [x] 11.5 Add API test for `GET /leave?from=&to=` — admin-wide listing with overlap semantics and optional employee_id filter
- [x] 11.6 Add API tests for `GET /availability/calendar` with `outlet_id` — closure blocks appear with correct type and is_day_off; leave blocks appear with correct type; without outlet_id behaves unchanged

## 12. Frontend — Outlets Page

- [x] 12.1 Create `frontend/src/pages/admin/outlets/OutletsPage.tsx` — list active outlets, create form (name + address), deactivate toggle
- [x] 12.2 Add outlet detail view (expand/modal) showing: outlet info, assigned employees list with assign/unassign controls, closures list with add/delete (date picker + type selector + name field)
- [x] 12.3 Register the Outlets page in `frontend/src/App.tsx` routing and add a nav link in the admin layout

## 13. Frontend — Employee Leave Panel

- [x] 13.1 Add a Leave tab to `frontend/src/pages/admin/employees/EmployeesPage.tsx` employee detail view (or a modal) showing the employee's leave records
- [x] 13.2 Implement add-leave form: date range picker (`from_date`, `to_date`), leave type dropdown (all six types with human-readable labels), optional notes; submits `POST /employees/{id}/leave`
- [x] 13.3 Implement delete-leave action calling `DELETE /employees/{id}/leave/{leave_id}` with confirmation

## 14. Frontend — Calendar Updates

- [x] 14.1 Add outlet filter dropdown to `frontend/src/pages/admin/availability/ScheduleCalendar.tsx` alongside the existing employee filter; fetches `GET /outlets` on mount; appends `outlet_id` to calendar API requests when selected
- [x] 14.2 Map `type="closure"` blocks to full-day allDay events with red/muted style and label `"Closed: {name}"`; click shows informational alert (no delete)
- [x] 14.3 Map `type="leave"` blocks to full-day allDay events with amber style and label `"{employee_name} — {leaveTypeLabel}"`; click shows confirm dialog → `DELETE /employees/{employee_id}/leave/{leave_id}` → re-fetch
- [x] 14.4 Add `leaveTypeLabels` map in `ScheduleCalendar.tsx` converting enum values to display strings (e.g. `annual_leave` → `"Annual Leave"`)

## 15. Final Checks

- [x] 15.1 Run `uv run ruff check src/ tests/` and fix any lint errors
- [x] 15.2 Run `uv run ruff format src/ tests/` to apply formatting
- [x] 15.3 Run `make test` and verify all tests pass with no deadlocks or regressions
