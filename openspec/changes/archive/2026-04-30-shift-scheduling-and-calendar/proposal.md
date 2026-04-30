## Why

The current availability rules are a static weekly template (day-of-week + time window) that repeat identically forever. Real-world employees follow shift rosters that change week to week — a manager publishes schedules manually, and individual days can have one-off exceptions (a swap, a sick day, an extra shift). Without concrete per-date schedule entries and an override mechanism, the system cannot accurately reflect who is actually available on any given day.

A calendar view is also needed so admins can visually inspect and manage staff schedules across day, week, and month horizons without mentally reconstructing the roster from a rules table.

## What Changes

- Add an `employee_schedules` table storing concrete date + time-window entries published by a manager (replaces the implicit recurrence of `availability_rules` for future-dated scheduling).
- Add an `employee_schedule_services` junction table scoping each schedule entry to specific services (mirrors existing `availability_rule_services` pattern).
- Add an `availability_overrides` table for one-off exceptions: a full day-off flag or a partial time-window replacement for a specific employee on a specific date.
- Update `AvailabilityService.check_slots()` to apply a three-level resolution: overrides → concrete schedules → fallback to existing recurring rules (no breaking change to existing behaviour).
- Add a `GET /availability/calendar` endpoint returning resolved schedule blocks for a date range and optional employee filter, suitable for direct consumption by a calendar UI.
- Add CRUD endpoints for `employee_schedules` and `availability_overrides`.
- Add a calendar tab to the admin availability page using FullCalendar (day / week / month views) with an employee filter dropdown.

## Capabilities

### New Capabilities

- `shift-scheduling`: Concrete per-date employee schedule entries — create, list (by date range + employee), and delete. Includes the `employee_schedule_services` junction and the three-level resolution logic in `AvailabilityService`.
- `availability-overrides`: One-off exceptions (full day-off or partial time-window replacement) scoped to an employee and a specific date — create, list, and delete.
- `schedule-calendar-view`: Admin calendar UI (FullCalendar, day/week/month) consuming the resolved `/availability/calendar` endpoint, with an employee filter. Shows availability blocks and override markers.

### Modified Capabilities

- `employee-availability`: The `check_slots()` resolution order changes — overrides are checked first, then concrete schedules, then existing recurring rules as fallback. No existing API contracts break; the new resolution is purely additive.

## Impact

- **Database**: 3 new tables (`employee_schedules`, `employee_schedule_services`, `availability_overrides`); 1 new Alembic migration; both conftest `_ALL_TABLES` / `ALL_TABLES` constants must be updated.
- **Backend**: `src/booking_agent/infrastructure/orm.py` (3 new ORM models), `src/booking_agent/domain/availability/` (new DAOs, updated service, new domain models), `src/booking_agent/api/` (new request/response models, new routes).
- **Frontend**: `frontend/src/pages/admin/availability/AvailabilityPage.tsx` gains a calendar tab; new `ScheduleCalendar.tsx` component; FullCalendar + plugins added to `package.json`.
- **Tests**: New integration tests for three-level resolution, new DAO tests for `EmployeeScheduleDAO` and `AvailabilityOverrideDAO`; unit tests for resolution logic.
- **No breaking changes**: Existing `availability_rules` table and endpoints are untouched; existing agent tools continue to work via the fallback path.
