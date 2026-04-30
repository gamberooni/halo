## ADDED Requirements

### Requirement: Calendar endpoint accepts optional outlet_id query parameter
`GET /availability/calendar?from=DATE&to=DATE&employee_id=OPTIONAL&outlet_id=OPTIONAL` SHALL accept an additional optional `outlet_id` query parameter. When provided, it is forwarded to `AvailabilityService.list_calendar_blocks()` to enable closure-aware resolution.

#### Scenario: Calendar endpoint filters by outlet_id
- **WHEN** `GET /availability/calendar?from=2026-12-01&to=2026-12-31&outlet_id=outlet-1` is called
- **THEN** the response includes closure blocks for any `business_closures` records that match `outlet_id="outlet-1"` in the date range

#### Scenario: Calendar endpoint without outlet_id behaves as before
- **WHEN** `GET /availability/calendar?from=2026-06-01&to=2026-06-07` is called without `outlet_id`
- **THEN** the response is identical to existing behaviour (no closure check applied)

### Requirement: Calendar view renders closure blocks as full-day outlet-closed events
The `ScheduleCalendar` component SHALL render `CalendarBlock` entries with `type="closure"` as full-day allDay events with a distinct red/muted style and a label of `"Closed: {closure.name}"`. These events SHALL NOT have a click-to-delete handler — closures are managed from the outlet detail page, not the calendar.

#### Scenario: Closure block renders as full-day red event
- **WHEN** a `CalendarBlock` with `type="closure"` and `is_day_off=True` is returned by the calendar API
- **THEN** the calendar renders a full-day event on that date with red/muted styling and the outlet closure name as the label

#### Scenario: Closure events are not clickable for deletion
- **WHEN** the admin clicks a closure block on the calendar
- **THEN** an informational alert is shown with the closure name and type; no delete action is available

### Requirement: Calendar view renders leave blocks as full-day per-employee leave events
The `ScheduleCalendar` component SHALL render `CalendarBlock` entries with `type="leave"` as full-day allDay events with a distinct amber/orange style and a label of `"{employee_name} — {leave_type}"` (with leave type displayed in human-readable form, e.g. "Annual Leave"). These events SHALL have a click-to-delete handler that calls `DELETE /employees/{employee_id}/leave/{leave_id}` and re-fetches.

#### Scenario: Leave block renders as full-day amber event
- **WHEN** a `CalendarBlock` with `type="leave"` is returned for an employee on a date
- **THEN** the calendar renders a full-day event in amber/orange with the employee name and leave type label

#### Scenario: Clicking a leave block prompts deletion
- **WHEN** the admin clicks a leave block on the calendar
- **THEN** a confirmation dialog is shown with the employee name, leave type, and date range; confirming calls `DELETE /employees/{employee_id}/leave/{leave_id}` and refreshes the calendar

### Requirement: Calendar view employee filter also fetches outlet filter
The `ScheduleCalendar` component SHALL add an optional outlet filter dropdown alongside the existing employee filter. When an outlet is selected, the `outlet_id` parameter is appended to the `GET /availability/calendar` request, causing closure blocks to appear for the selected outlet.

#### Scenario: Selecting an outlet shows closure blocks
- **WHEN** the admin selects an outlet in the outlet filter dropdown
- **THEN** the calendar re-fetches with `outlet_id` and closure blocks appear for any closure dates at that outlet

#### Scenario: Clearing the outlet filter removes closure blocks
- **WHEN** the admin clears the outlet filter (sets it back to "All outlets" / none)
- **THEN** the calendar re-fetches without `outlet_id` and closure blocks disappear
