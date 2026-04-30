## Why

The system currently has no concept of physical outlets/locations, no way to record typed employee absences spanning multiple days, and no mechanism to block all bookings on days when the business is closed. Without these, availability resolution is incomplete — a confirmed booking can land on a public holiday, an employee on maternity leave, or at a branch that doesn't exist.

## What Changes

- Add an `outlets` entity (name, address, active flag) as the anchor for location-scoped closures and employee assignments.
- Add an `employee_outlets` junction table so employees can be assigned to one or more outlets.
- Add a `business_closures` table scoped to an outlet, covering both public holidays and planned closures (renovation, stock take, etc.) for a specific date.
- Add an `employee_leaves` table for multi-day typed absences: `annual_leave`, `sick_leave`, `maternity_leave`, `paternity_leave`, `emergency_leave`, `other`.
- Update `AvailabilityService.check_slots()` to prepend two new priority levels: business closure (highest — blocks the whole outlet) → employee leave → existing chain unchanged.
- Update `AvailabilityService.list_calendar_blocks()` to emit new `"closure"` and `"leave"` block types.
- Add `outlet_id` as an optional parameter to `check_slots()` and `list_calendar_blocks()` for outlet-scoped queries.
- Add CRUD API endpoints for outlets, closures, and employee leave.
- Add outlet management UI, leave management in the employee detail view, and closures management in the outlet detail view.
- Extend the calendar view to render closure and leave blocks.

## Capabilities

### New Capabilities

- `outlet-management`: Outlets as a first-class entity — create, list, update, deactivate. Employee–outlet assignment (many-to-many). Outlet scoping on availability queries.
- `business-closures`: Date-specific outlet closures (public holidays and planned closures). Closure is the highest-priority layer in availability resolution — blocks all employees at the outlet on that date regardless of individual schedules or overrides.
- `employee-leave`: Multi-day typed employee absences (annual, sick, maternity, paternity, emergency, other). Leave sits above per-date overrides in the resolution chain — if an employee is on leave covering a date, they have no availability.

### Modified Capabilities

- `employee-availability`: `check_slots()` resolution order gains two new layers at the top: (0) business closure check, (1) employee leave check, before the existing override → schedule → rule chain. The `check_slots()` and `list_calendar_blocks()` signatures gain an optional `outlet_id` parameter. `CalendarBlock.type` expands to include `"closure"` and `"leave"`. No existing behaviour changes when no closure or leave record exists for the queried date.
- `calendar-management`: The calendar view gains visual rendering for `"closure"` (full-day red block per outlet) and `"leave"` (full-day per-employee amber block with leave type label) block types. The `GET /availability/calendar` endpoint gains an optional `outlet_id` query parameter.

## Impact

- **Database**: 4 new tables (`outlets`, `employee_outlets`, `business_closures`, `employee_leaves`); 1 new Alembic migration; both conftest `_ALL_TABLES` / `ALL_TABLES` constants must be updated.
- **Backend**: 3 new ORM models + 1 junction; 3 new domain models; 3 new DAOs; `AvailabilityService` updated; new API routes for outlets, closures, and leave.
- **Frontend**: New Outlets admin page; leave panel on employee detail page; closures panel on outlet detail page; calendar block type handling extended in `ScheduleCalendar.tsx`.
- **No breaking changes**: All existing `check_slots()` callers without `outlet_id` continue working identically. The resolution chain is purely additive — new layers only fire when matching records exist.
