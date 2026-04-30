## 1. Database Migration

- [x] 1.1 Create Alembic revision `add_employee_schedules_and_availability_overrides` with `employee_schedules` table (`id`, `employee_id` FK→employees CASCADE, `date`, `start_time`, `end_time`, `notes`, `created_at`, `updated_at`; unique on `(employee_id, date, start_time, end_time)`)
- [x] 1.2 Add `employee_schedule_services` junction table to the same migration (`schedule_id` FK→employee_schedules CASCADE, `service_id` FK→services CASCADE; composite PK)
- [x] 1.3 Add `availability_overrides` table to the same migration (`id`, `employee_id` FK→employees CASCADE, `date`, `is_day_off` default false, `start_time`, `end_time`, `notes`, `created_at`, `updated_at`; unique on `(employee_id, date)`)
- [x] 1.4 Run `uv run alembic upgrade head` and verify all three tables exist with correct constraints
- [x] 1.5 Run `make test-db-migrate` to apply the migration to the test DB
- [x] 1.6 Add `employee_schedules, employee_schedule_services, availability_overrides` to `_ALL_TABLES` in `tests/conftest.py`
- [x] 1.7 Add the same three table names to `ALL_TABLES` in `tests/integration/conftest.py`

## 2. ORM Models

- [x] 2.1 Add `EmployeeScheduleORM` to `src/booking_agent/infrastructure/orm.py` with all columns, `BaseEntityMixin`, FK to `employees`, and the unique constraint
- [x] 2.2 Add `EmployeeScheduleServiceORM` junction model to `orm.py` (mirrors `AvailabilityRuleService` pattern)
- [x] 2.3 Add `AvailabilityOverrideORM` to `orm.py` with all columns, `BaseEntityMixin`, FK to `employees`, and the unique constraint on `(employee_id, date)`

## 3. Domain Models

- [x] 3.1 Add `EmployeeSchedule(BaseModel)` to `src/booking_agent/domain/availability/models.py` with all fields and `new()` classmethod; validate `end_time > start_time`
- [x] 3.2 Add `AvailabilityOverride(BaseModel)` to `models.py` with all fields and `new()` classmethod; validate that `is_day_off=False` requires both `start_time` and `end_time`
- [x] 3.3 Add `CalendarBlock(BaseModel)` to `models.py` with `employee_id`, `date`, `start_time`, `end_time`, `type` (Literal), `is_day_off`, `notes`, `schedule_id`, `override_id`

## 4. DAOs

- [x] 4.1 Add `EmployeeScheduleDAO` to `src/booking_agent/domain/availability/dao.py` as a `@dataclass(session)` with `create()`, `list_by_range()`, and `delete()` methods; `create()` inserts schedule row + junction rows in one transaction and catches `IntegrityError` → `ValueError`
- [x] 4.2 Add module-level `_schedule_from_row(row, service_ids)` helper and `_load_schedule_service_ids(schedule_ids)` batch-loader to `dao.py`
- [x] 4.3 Add `AvailabilityOverrideDAO` to `dao.py` as a `@dataclass(session)` with `create()`, `list_by_range()`, `get_for_date()`, and `delete()` methods; `create()` catches `IntegrityError` → `ValueError`

## 5. Service Layer

- [x] 5.1 Update `AvailabilityService.__post_init__` in `src/booking_agent/domain/availability/service.py` to instantiate `_schedule_dao: EmployeeScheduleDAO` and `_override_dao: AvailabilityOverrideDAO` alongside the existing `_rule_dao`
- [x] 5.2 Update `check_slots()` to apply three-level resolution: call `_override_dao.get_for_date()` first; if day-off return `[]`; if partial override use that window; else call `_schedule_dao.list_by_range()` for the date; else fall back to existing rule lookup
- [x] 5.3 Add `add_schedule()`, `list_schedules()`, `delete_schedule()` methods delegating to `_schedule_dao`
- [x] 5.4 Add `add_override()`, `list_overrides()`, `delete_override()` methods delegating to `_override_dao`
- [x] 5.5 Add `list_calendar_blocks()` to `AvailabilityService`: bulk-fetch overrides, schedules, and rules for the date range; iterate `(employee_id, date)` pairs applying resolution priority; return `list[CalendarBlock]` ordered by `(date, employee_id, start_time)`; enforce max 42-day range

## 6. API Models

- [x] 6.1 Add `ScheduleCreate(BaseModel)` and `ScheduleOut(BaseModel)` to `src/booking_agent/api/models/availability.py` with a `from_domain()` factory; validate `end_time > start_time` on `ScheduleCreate`
- [x] 6.2 Add `OverrideCreate(BaseModel)` and `OverrideOut(BaseModel)` to `api/models/availability.py`; add `@model_validator` that requires `start_time`/`end_time` when `is_day_off=False`
- [x] 6.3 Add `CalendarBlockOut(BaseModel)` to `api/models/availability.py` with a `from_domain()` factory
- [x] 6.4 Add `CalendarQuery` query-params model (or inline `Query` params) enforcing `from ≤ to` and max 42-day range

## 7. API Routes

- [x] 7.1 Add `POST /availability/schedules` route to `src/booking_agent/api/routes/availability.py`; return 201 `ScheduleOut`; map `ValueError` → 409
- [x] 7.2 Add `GET /availability/schedules` route with `from`, `to`, optional `employee_id` query params; return `list[ScheduleOut]`
- [x] 7.3 Add `DELETE /availability/schedules/{schedule_id}` route; return 204 on success, 404 on miss
- [x] 7.4 Add `POST /availability/overrides` route; return 201 `OverrideOut`; map `ValueError` → 409; rely on Pydantic 422 for missing times
- [x] 7.5 Add `GET /availability/overrides` route with `from`, `to`, optional `employee_id` query params; return `list[OverrideOut]`
- [x] 7.6 Add `DELETE /availability/overrides/{override_id}` route; return 204 on success, 404 on miss
- [x] 7.7 Add `GET /availability/calendar` route with `from`, `to`, optional `employee_id` query params; return `list[CalendarBlockOut]`; all seven new routes require `require_admin`

## 8. Tests — Unit

- [x] 8.1 Add unit tests for `EmployeeSchedule.new()` and `AvailabilityOverride.new()` validation (end < start raises, partial override without times raises)
- [x] 8.2 Add unit tests for `_compute_free_slots` / `check_slots` resolution logic using mocked DAOs: day-off override returns `[]`; partial override uses override window; schedule supersedes rule; rule used as fallback; `employee_id=None` skips override+schedule

## 9. Tests — Integration (DAO)

- [x] 9.1 Add `EmployeeScheduleDAO` integration tests: create persists row + junction; duplicate raises `ValueError`; `list_by_range` filters by date and employee; delete returns `False` for unknown id
- [x] 9.2 Add `AvailabilityOverrideDAO` integration tests: create day-off and partial-window overrides; duplicate `(employee_id, date)` raises `ValueError`; `get_for_date` returns `None` when missing; `list_by_range` respects date bounds

## 10. Tests — Integration (API)

- [x] 10.1 Add API integration tests for `POST/GET/DELETE /availability/schedules` covering 201, 409, 404, and date-range filtering
- [x] 10.2 Add API integration tests for `POST/GET/DELETE /availability/overrides` covering 201, 409, 422 (missing times), and 404
- [x] 10.3 Add API integration test for `GET /availability/calendar` covering: returns blocks for range; employee filter; override block has `type=\"override\"` and `is_day_off=True`; recurring rule fills days with no schedule

## 11. Frontend — Dependencies

- [x] 11.1 Add `@fullcalendar/core`, `@fullcalendar/react`, `@fullcalendar/daygrid`, `@fullcalendar/timegrid`, and `@fullcalendar/interaction` to `frontend/package.json` and run `npm install`
- [x] 11.2 Verify `npm run build` succeeds with no FullCalendar-related type or module errors

## 12. Frontend — Calendar Component

- [x] 12.1 Create `frontend/src/pages/admin/availability/ScheduleCalendar.tsx` with FullCalendar configured for `timeGridWeek` as default view and `dayGridMonth` / `timeGridDay` as alternate views
- [x] 12.2 Add employee filter dropdown (single-select, \"All employees\" option) as controlled state in `ScheduleCalendar`
- [x] 12.3 Implement `useDatesSet` callback to re-fetch `GET /availability/calendar?from=&to=&employee_id=` whenever the view range or employee filter changes
- [x] 12.4 Map `type=\"schedule\"` and `type=\"rule\"` blocks to FullCalendar `backgroundEvents` coloured by employee (deterministic palette by index)
- [x] 12.5 Map `type=\"override\"` blocks to foreground events: `is_day_off=True` → red/muted style; partial window → amber style
- [x] 12.6 Add click handler on override events showing a popover with employee name, date, time window, type, and notes; include a \"Delete override\" button that calls `DELETE /availability/overrides/{id}` and re-fetches
- [x] 12.7 Add a click handler on schedule events showing a popover with schedule details and a \"Delete schedule\" button that calls `DELETE /availability/schedules/{id}` and re-fetches

## 13. Frontend — Availability Page Integration

- [x] 13.1 Add a \"Calendar\" tab to `frontend/src/pages/admin/availability/AvailabilityPage.tsx` alongside the existing \"Rules\" tab
- [x] 13.2 Render `<ScheduleCalendar />` when the Calendar tab is active (lazy-mount to avoid unnecessary fetches)
- [x] 13.3 Verify the existing Rules tab and all existing CRUD operations are unaffected

## 14. Final Checks

- [x] 14.1 Run `uv run ruff check src/ tests/` and fix any lint errors
- [x] 14.2 Run `uv run ruff format src/ tests/` to apply formatting
- [x] 14.3 Run `uv run ty check` and fix any type errors
- [x] 14.4 Run `make test` and verify all tests pass with no deadlocks
