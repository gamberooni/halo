## Context

The booking agent currently models employee availability as a static weekly template: each `availability_rules` row encodes a `day_of_week` + time window that repeats identically every week. This works for employees with fixed hours but cannot represent real-world shift rosters where a manager publishes concrete per-date schedules that change week to week.

The proposed change adds two new data primitives:
- **`employee_schedules`** — concrete dated work blocks published by an admin, replacing the implicit weekly recurrence for future-dated scheduling
- **`availability_overrides`** — one-off exception records (full day off or a partial window replacement) scoped to a specific employee+date

The existing `availability_rules` table is preserved unchanged as a **fallback**. No existing API contracts or agent tools break.

A calendar UI (FullCalendar) is added to make the combined schedule visible across day/week/month views with an employee filter.

**Current state of relevant files:**
- `src/booking_agent/domain/availability/dao.py` — `AvailabilityRuleDAO`
- `src/booking_agent/domain/availability/service.py` — `AvailabilityService` with `check_slots()`
- `src/booking_agent/domain/availability/models.py` — `AvailabilityRule`, `TimeSlot`
- `src/booking_agent/infrastructure/orm.py` — `AvailabilityRule` ORM model, `AvailabilityRuleService` junction
- `src/booking_agent/api/routes/availability.py` — 4 existing endpoints
- `src/booking_agent/api/models/availability.py` — request/response models
- `frontend/src/pages/admin/availability/AvailabilityPage.tsx` — single-file rules page

---

## Goals / Non-Goals

**Goals:**
- Add `employee_schedules` table and `EmployeeScheduleDAO` / `EmployeeSchedule` domain model
- Add `employee_schedule_services` junction table (mirrors `availability_rule_services` pattern)
- Add `availability_overrides` table and `AvailabilityOverrideDAO` / `AvailabilityOverride` domain model
- Update `AvailabilityService.check_slots()` with three-level resolution: override → schedule → rule fallback
- Add `AvailabilityService.list_calendar_blocks()` for resolved range queries
- Add `GET /availability/calendar`, `POST/GET/DELETE /availability/schedules`, `POST/GET/DELETE /availability/overrides` endpoints
- Add FullCalendar-based calendar tab to admin availability page with employee filter
- Single Alembic migration covering all three new tables; update both `_ALL_TABLES` / `ALL_TABLES` conftest constants

**Non-Goals:**
- Rotation formula / cycle support (e.g. Week A / Week B) — arbitrary roster is sufficient
- Recurring overrides (e.g. every Monday off) — one-off exceptions only
- Appointment overlap display in the calendar — availability blocks only
- Agent tool changes — existing `check_availability` and `get_availability_rules` tools are untouched
- Any changes to existing `availability_rules` table, API, or seed data

---

## Decisions

### Decision 1: Preserve existing `availability_rules` as fallback, not replace it

**Choice:** Keep `availability_rules` and its endpoints completely untouched. New tables are purely additive. `check_slots()` falls back to rules when no concrete schedule exists.

**Rationale:** Zero risk of breaking existing bookings or agent behaviour. The rules table continues to serve as a useful default template for employees who haven't had their schedule explicitly published yet. A rewrite/replace approach would require migrating all existing rule data and updating the seed command.

**Alternative considered:** Deprecate `availability_rules` and require all availability to come from `employee_schedules`. Rejected — too much churn, breaks the seed command, and removes a useful "baseline" concept.

---

### Decision 2: Single migration for all three new tables

**Choice:** One Alembic revision adds `employee_schedules`, `employee_schedule_services`, and `availability_overrides` together.

**Rationale:** The three tables have no interdependencies and are all part of the same conceptual feature. Splitting them into separate migrations adds revision chain noise without benefit. Both conftest `_ALL_TABLES` / `ALL_TABLES` constants are updated in the same PR alongside the migration (per AGENTS.md rules).

---

### Decision 3: DAO classes as `@dataclass` accepting `AsyncSession` directly

**Choice:** `EmployeeScheduleDAO` and `AvailabilityOverrideDAO` follow the exact same pattern as `AvailabilityRuleDAO` — `@dataclass` with `session: AsyncSession`, no internal session lifecycle management.

**Rationale:** Consistency with existing DAO layer. Session lifecycle is managed by the service or the FastAPI dependency. Deviation would require updating the `AvailabilityService` factory in `api/deps.py`.

---

### Decision 4: `AvailabilityService` holds all three DAOs

**Choice:** `AvailabilityService.__post_init__` creates `_rule_dao: AvailabilityRuleDAO`, `_schedule_dao: EmployeeScheduleDAO`, and `_override_dao: AvailabilityOverrideDAO`, all sharing the same `session`.

**Rationale:** `check_slots()` and `list_calendar_blocks()` need to query all three sources in a single logical operation. Splitting into separate services would force the caller to coordinate three async calls and do the resolution logic outside the domain layer.

---

### Decision 5: `list_calendar_blocks()` iterates employees + dates in Python, not SQL

**Choice:** For a given date range, `list_calendar_blocks()` first bulk-fetches all overrides, schedules, and rules for the range, then iterates in Python to apply the resolution priority per `(employee_id, date)`.

**Rationale:** The resolution logic (override → schedule → rule) is conditional and branching — expressing it as a SQL `COALESCE` or `LATERAL` join would be complex and brittle. Bulk-fetching three tables and resolving in Python keeps the query layer simple and the logic testable in unit tests. For typical calendar ranges (1 week per employee), the data volume is small (O(employees × days × slots) ≈ tens of rows).

**Alternative considered:** A single SQL query with `CASE WHEN` priority logic. Rejected — difficult to maintain and hard to test independently.

---

### Decision 6: `CalendarBlockOut` carries `type`, `is_day_off`, `schedule_id`, and `override_id`

**Choice:** The calendar API response includes the resolution source type (`"schedule"`, `"rule"`, `"override"`) and the source row IDs.

**Rationale:** The frontend needs the type to apply visual styling (working block vs override marker). The source IDs enable the UI to issue targeted DELETE calls without a secondary lookup. Without them, the UI would need a separate fetch to find the right ID before deleting.

---

### Decision 7: FullCalendar events model — background events for working blocks, foreground events for overrides

**Choice:** `type="schedule"` and `type="rule"` blocks render as FullCalendar `backgroundEvents` (semi-transparent, non-interactive fill). `type="override"` blocks render as standard events with a distinct colour (day-off = red/muted; partial window override = amber).

**Rationale:** Background events are the standard FullCalendar pattern for "this time is available" context. Overrides are actionable (admin may want to delete them), so they should be fully interactive foreground events with a click handler.

**Alternative considered:** All blocks as foreground events. Rejected — working blocks would visually dominate and make the calendar noisy for employees with long contiguous shifts.

---

### Decision 8: Employee colour assignment is deterministic (index-based)

**Choice:** Assign calendar event colours from a fixed palette indexed by employee list position, not by any employee attribute.

**Rationale:** No employee metadata (e.g. a `color` field) exists on the `Employee` model. Index-based assignment is stateless and consistent within a session. A persistent colour-per-employee would require a new column, which is out of scope.

---

## Risks / Trade-offs

**[Risk] `list_calendar_blocks()` fan-out over a wide date range is slow** → Mitigation: Enforce a max range of 42 days (6 weeks) on the `GET /availability/calendar` endpoint via a `@model_validator` on the query params. This covers any month-view calendar request.

**[Risk] `check_slots()` makes up to 3 extra DB queries per call (override + schedule lookups)** → Mitigation: The two new lookups (`get_for_date` and `list_by_range` for a single date) are single-row point queries with indexed `(employee_id, date)` columns. Latency impact is negligible for single-day slot checks.

**[Risk] `ALL_TABLES` conftest deadlock if new tables are omitted** → Mitigation: Tracked as an explicit task. Both conftest files (`tests/conftest.py` `_ALL_TABLES` and `tests/integration/conftest.py` `ALL_TABLES`) must be updated in the same commit as the migration.

**[Risk] FullCalendar bundle size increase** → Mitigation: FullCalendar v6 is tree-shaken by Vite; only the three plugins (`daygrid`, `timegrid`, `interaction`) are imported. Estimated bundle addition is ~100 KB gzipped, acceptable for an admin-only page.

**[Risk] Concurrent override + schedule creation for same employee+date** → Mitigation: The `UNIQUE (employee_id, date)` constraint on `availability_overrides` and the `UNIQUE (employee_id, date, start_time, end_time)` constraint on `employee_schedules` are enforced at the DB level; the DAO catches `IntegrityError` and raises `ValueError`, which the route converts to 409.

---

## Migration Plan

1. Run `uv run alembic revision --autogenerate -m "add_employee_schedules_and_availability_overrides"` then review the generated file.
2. Verify the migration includes `employee_schedules`, `employee_schedule_services`, and `availability_overrides` with all constraints.
3. Apply to dev DB: `uv run alembic upgrade head`
4. Apply to test DB: `make test-db-migrate`
5. Update `_ALL_TABLES` in `tests/conftest.py` and `ALL_TABLES` in `tests/integration/conftest.py` to add `employee_schedules, employee_schedule_services, availability_overrides` (in the same commit as the migration).
6. Run `make test` to verify no deadlocks and existing tests still pass.

**Rollback:** `uv run alembic downgrade -1` drops the three new tables. No data in existing tables is touched.

---

## Open Questions

- **Override semantics for partial-window**: When a partial-window override (`is_day_off=False`) is active, it replaces the entire day's availability with a single window. If an employee has multiple schedule entries on that date (e.g. split shift), the override collapses them to one window. Is this the intended behaviour, or should partial overrides only replace a matching schedule entry? *Assumption: replace all — simplest and consistent with day-off semantics.*

- **Calendar range limit**: 42 days is proposed as the max range for `GET /availability/calendar`. Should this be configurable via settings, or hardcoded as a validation constant?

- **Deleting a schedule entry when appointments exist**: Currently no check prevents deleting a schedule entry that has confirmed appointments booked within it. Should the DELETE endpoint warn or block if the removed window contains upcoming appointments? *Out of scope for this change — consistent with existing rule-delete behaviour.*
