## Context

The booking system has no concept of physical outlets, no multi-day typed employee absence records, and no mechanism to block all bookings on dates when the business is closed. Availability resolution is currently a 5-level chain (override → schedule → timetable rule → availability rule); this change prepends two new levels at the top (closure → leave) and introduces the outlet entity that closures are scoped to.

**Current relevant files:**
- `src/booking_agent/domain/availability/service.py` — `AvailabilityService.check_slots()` and `list_calendar_blocks()` to be extended
- `src/booking_agent/domain/availability/models.py` — `CalendarBlock`, `CalendarBlockType` to be expanded
- `src/booking_agent/infrastructure/orm.py` — new ORM models added here
- `src/booking_agent/api/routes/availability.py` — `GET /availability/calendar` gains `outlet_id`
- `src/booking_agent/api/routes/employees.py` — new leave sub-routes added here
- `src/booking_agent/api/app.py` — new outlet and leave routers registered
- `frontend/src/pages/admin/availability/ScheduleCalendar.tsx` — closure + leave block rendering, outlet filter
- `tests/conftest.py` + `tests/integration/conftest.py` — `_ALL_TABLES` / `ALL_TABLES` updated

---

## Goals / Non-Goals

**Goals:**
- Add `outlets` as a first-class entity with employee assignment (many-to-many)
- Add `business_closures` scoped to an outlet for a specific date (public holiday or planned closure)
- Add `employee_leaves` for multi-day typed absences with DAO-level overlap detection
- Prepend closure and leave checks to `check_slots()` and `list_calendar_blocks()`
- Add `outlet_id` as an optional parameter to both availability methods and the calendar API endpoint
- Extend `CalendarBlock` with `"closure"` and `"leave"` types plus `leave_id`/`closure_id` source fields
- Admin CRUD API for outlets, closures, and employee leave
- Frontend: new Outlets page, leave panel on employee page, outlet filter + new block types in calendar

**Non-Goals:**
- Leave approval workflows or entitlement tracking (blocking only)
- Half-day leave granularity
- Auto-population of public holidays from external calendars
- Outlet-scoped availability rules (rules remain global or per-employee, not per-outlet)
- Agent tool changes — existing `check_availability` tool is not modified in this change

---

## Decisions

### Decision 1: Outlets live in a new `domain/outlets/` domain module

**Choice:** Create `src/booking_agent/domain/outlets/` with `models.py`, `dao.py`, `service.py`, following the exact same pattern as `domain/employees/`. The `OutletDAO` manages both outlet CRUD and employee assignment operations.

**Rationale:** Consistent with the project's bounded-context domain layout. Outlets, closures, and employee-outlet assignments are all outlet-domain concerns. A single `OutletService` keeps the API route handler thin.

**Alternative considered:** Merge outlet management into the employee domain. Rejected — outlets are a separate concept from employees; mixing them would bloat `EmployeeService` and break the single-responsibility principle.

---

### Decision 2: Business closures and employee leave live in new domain modules, not inside `domain/availability/`

**Choice:** `src/booking_agent/domain/closures/` and `src/booking_agent/domain/leaves/` as separate modules, each with their own `models.py`, `dao.py`, and `service.py`.

**Rationale:** Closures are a property of outlets, not of availability rules. Leaves are a property of employees. Housing them inside `availability` would create cross-domain coupling. `AvailabilityService` injects the new DAOs (same session-sharing pattern already used for `AppointmentDAO`).

**Alternative considered:** Embed all three new tables in `domain/availability/`. Rejected — it would make `availability/dao.py` a 400+ line file with three unrelated concerns.

---

### Decision 3: `AvailabilityService` injects `BusinessClosureDAO` and `EmployeeLeaveDAO` in `__post_init__`

**Choice:** `AvailabilityService.__post_init__` creates `_closure_dao: BusinessClosureDAO` and `_leave_dao: EmployeeLeaveDAO` from the shared session, alongside existing `_rule_dao`, `_schedule_dao`, `_override_dao`.

**Rationale:** Consistent with the existing DAO injection pattern in `AvailabilityService`. All DAOs share the same `AsyncSession`, so there is no transaction boundary issue. The service remains the single coordinator for availability resolution.

**Alternative considered:** A separate `ClosureAwareAvailabilityService` subclass. Rejected — it would duplicate method dispatch and obscure the unified resolution chain.

---

### Decision 4: Leave overlap detection is application-level, not a DB constraint

**Choice:** `EmployeeLeaveDAO.create()` executes a pre-insert SELECT to detect overlapping ranges (`existing.from_date <= new.to_date AND existing.to_date >= new.from_date`) before inserting. Raises `ValueError` on overlap.

**Rationale:** PostgreSQL exclusion constraints with range types require the `btree_gist` extension and `daterange` columns, adding migration complexity. An application-level check using a standard SELECT is simpler, testable, and sufficient for the expected write volume (leave is created infrequently).

**Risk:** A race condition exists if two concurrent requests create overlapping leave for the same employee simultaneously. Mitigated by the fact that leave creation is an admin-only action and rarely happens concurrently. A DB-level exclusion constraint can be added later if needed.

---

### Decision 5: `list_calendar_blocks` closure logic emits one block per employee per closure date

**Choice:** When an outlet closure is found for a date, `list_calendar_blocks` emits one `type="closure"` block per employee in the iteration set for that date (rather than one shared block). The block carries the employee's `employee_id`.

**Rationale:** FullCalendar renders events per time slot. A single "outlet closed" event without an employee ID cannot be correctly positioned relative to per-employee rows in the calendar. Emitting per-employee closure blocks is consistent with how override and leave blocks are emitted.

**Alternative considered:** Emit one closure block with `employee_id=None` and let the frontend span all employees. Rejected — requires special-case rendering logic in the frontend and breaks the uniform block shape consumed by the calendar component.

---

### Decision 6: Leave records are fetched for `list_calendar_blocks` using `list_by_range` (overlap semantics)

**Choice:** `EmployeeLeaveDAO.list_by_range(from_date, to_date)` returns leave records that **overlap** the query window (i.e. `leave.from_date <= to_date AND leave.to_date >= from_date`), not just those fully contained within it. Results are stored in a `dict[(employee_id, date), EmployeeLeave]` by expanding each leave record across all dates in its range that fall within the calendar window.

**Rationale:** A 14-day leave starting 2 days before the calendar window must still mark the first day of the window as a leave day. The expansion from range → per-date map happens once in Python before the iteration loop, matching the existing bulk-prefetch pattern for overrides and schedules.

**Performance note:** For a 42-day calendar window with N employees, the expansion is at most `N × 42` iterations — the same order as the existing outer loop. Leave records are expected to be sparse.

---

### Decision 7: New routers — outlets at `/outlets`, leave at `/employees/{id}/leave` and `/leave`

**Choice:**
- `src/booking_agent/api/routes/outlets.py` — all outlet CRUD and closure routes
- Leave routes are appended to `src/booking_agent/api/routes/employees.py` (employee-scoped: `POST/GET/DELETE /employees/{id}/leave`) and a new `src/booking_agent/api/routes/leave.py` for `GET /leave` (admin-wide listing)
- Both new router files registered in `src/booking_agent/api/app.py`

**Rationale:** Leave under `/employees/{id}/leave` is semantically clear (leave is an employee property) and keeps the employee route file cohesive. The admin-wide `GET /leave` is separate because it crosses employee boundaries, similar to how `/availability` is separate from `/availability/rules`.

---

### Decision 8: `assign_employee` is idempotent via INSERT … ON CONFLICT DO NOTHING

**Choice:** `OutletDAO.assign_employee()` uses `INSERT INTO employee_outlets … ON CONFLICT (employee_id, outlet_id) DO NOTHING` rather than checking existence first.

**Rationale:** Eliminates a read-before-write race condition. The `ON CONFLICT DO NOTHING` pattern is already used elsewhere in the codebase (e.g. junction table inserts). No error is raised on duplicate assignment; the operation is naturally idempotent.

---

## Risks / Trade-offs

**[Risk] Leave overlap race condition on concurrent admin writes** → Mitigation: Admin-only endpoint; concurrent leave creation for the same employee is an unlikely operational scenario. Acceptable for now; DB exclusion constraint (`daterange` + `btree_gist`) can be added in a follow-up if needed.

**[Risk] `list_calendar_blocks` N+1 for closure blocks when `employee_id=None`** → Mitigation: When `outlet_id` is provided, closure blocks are pre-fetched in bulk for the entire date range. The iteration only needs a dict lookup per `(outlet_id, date)` — no per-day DB calls. Leave records are also bulk-fetched. The existing N+1 for rule fallback (one query per employee × date without a schedule) is pre-existing and not addressed in this change.

**[Risk] `check_slots` called without `outlet_id` misses closure blocks** → Accepted trade-off by design. Closure checks are opt-in via `outlet_id`. Existing callers (agent tools, `SmartBookingService.book()`) are unaffected. Operators who want closure enforcement must pass `outlet_id`.

**[Risk] `ALL_TABLES` deadlock if new tables are omitted from conftest** → Mitigation: Both `tests/conftest.py` (`_ALL_TABLES`) and `tests/integration/conftest.py` (`ALL_TABLES`) must be updated in the same commit as the migration. `outlets`, `employee_outlets`, `business_closures`, and `employee_leaves` must all be added.

---

## Migration Plan

1. Generate Alembic revision: `uv run alembic revision --autogenerate -m "add_outlets_employee_leaves_business_closures"`
2. Verify the generated migration covers: `outlets` (with unique on `name`), `employee_outlets` (composite PK, both cascade FKs), `business_closures` (unique on `(outlet_id, date)`, cascade FK to `outlets`), `employee_leaves` (cascade FK to `employees`, `CHECK (to_date >= from_date)`)
3. Apply to dev DB: `uv run alembic upgrade head`
4. Apply to test DB: `make test-db-migrate`
5. Update `_ALL_TABLES` in `tests/conftest.py` and `ALL_TABLES` in `tests/integration/conftest.py`
6. Run `make test` to verify no deadlocks and all existing tests pass

**Rollback:** `uv run alembic downgrade -1` drops the four new tables. No data in existing tables is modified.

---

## Open Questions

- **Outlet-scoped availability rules (future):** Should `availability_rules` eventually support an `outlet_id` scope so a rule only applies at a specific outlet? Out of scope for this change but worth tracking for the timetable-periods change.
- **Agent tool `outlet_id` threading:** The `check_availability` agent tool currently calls `check_slots()` without `outlet_id`. Should the agent be outlet-aware? Left for a follow-up change once the outlet concept is established in the admin UI.
- **Leave type display names:** The frontend renders leave types as human-readable strings (e.g. `"annual_leave"` → `"Annual Leave"`). A small utility map in the frontend is sufficient; no backend change needed.
