## MODIFIED Requirements

### Requirement: Calendar view renders closure blocks as full-day outlet-closed events
The `ScheduleCalendar` component SHALL render `CalendarBlock` entries with `type="closure"` as full-day allDay events with a distinct red/muted style and a label of `"Closed: {closure.name}"`. These events SHALL NOT have a click-to-delete handler — closures are managed from the dedicated `/admin/closures` page, not the calendar. Consecutive closure blocks for the same `closure_id` SHALL be merged into a single spanning event per the `multi-day-calendar-spans` capability.

#### Scenario: Closure block renders as full-day red event
- **WHEN** a `CalendarBlock` with `type="closure"` and `is_day_off=True` is returned by the calendar API
- **THEN** the calendar renders a full-day event on that date with red/muted styling and the outlet closure name as the label

#### Scenario: Closure events are not clickable for deletion
- **WHEN** the admin clicks a closure block on the calendar
- **THEN** an informational alert is shown with the closure name and type; no delete action is available; the alert mentions closures are managed from the Closures page

## ADDED Requirements

### Requirement: Calendar availability service uses date-range overlap for closure lookup
`AvailabilityService.list_calendar_blocks()` SHALL change its closure check from `business_closures.date = :d` to `business_closures.from_date <= :d AND business_closures.to_date >= :d`. This ensures a single multi-day closure row causes closure blocks to be emitted for every date within its range.

#### Scenario: Single multi-day closure row produces blocks for each covered date
- **WHEN** a closure row has `from_date = "2026-12-24"` and `to_date = "2026-12-26"` for outlet `"o1"`
- **THEN** `list_calendar_blocks(from="2026-12-24", to="2026-12-31", outlet_id="o1")` returns closure blocks for Dec 24, Dec 25, and Dec 26

#### Scenario: Date outside closure range produces no closure block
- **WHEN** a closure row has `from_date = "2026-12-24"` and `to_date = "2026-12-26"`
- **THEN** no closure block is emitted for `2026-12-27`
