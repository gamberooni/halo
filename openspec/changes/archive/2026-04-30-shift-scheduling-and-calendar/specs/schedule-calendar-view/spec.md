## ADDED Requirements

### Requirement: Calendar endpoint returns resolved schedule blocks for a date range
The HTTP API SHALL expose `GET /availability/calendar?from=DATE&to=DATE&employee_id=OPTIONAL` (admin auth required). It SHALL return `list[CalendarBlockOut]`, where each block represents a resolved availability window after applying the three-level priority logic (overrides → concrete schedules → recurring rules). The response SHALL be suitable for direct consumption by a calendar UI without further client-side resolution.

`CalendarBlockOut` SHALL include: `employee_id: str`, `date: str` (ISO 8601), `start_time: str`, `end_time: str`, `type: Literal["schedule", "rule", "override"]` (source of the block), `is_day_off: bool` (true when an override marks the day as unavailable), `notes: str | None`, `schedule_id: str | None`, `override_id: str | None`.

#### Scenario: Returns schedule blocks for a date range
- **WHEN** `GET /availability/calendar?from=2026-06-01&to=2026-06-07` is called
- **THEN** HTTP 200 is returned with one `CalendarBlockOut` per resolved availability window per employee per day in that range

#### Scenario: Filters by employee_id when provided
- **WHEN** `GET /availability/calendar?from=2026-06-01&to=2026-06-07&employee_id=emp-1` is called
- **THEN** only blocks for `emp-1` are returned

#### Scenario: Override day-off appears as block with is_day_off=true
- **WHEN** an override with `is_day_off=True` exists for `emp-1` on 2026-06-03 and the calendar endpoint is called for that range
- **THEN** a block appears for that date with `is_day_off=True` and `type="override"`

#### Scenario: Recurring rule fills days with no concrete schedule
- **WHEN** no `employee_schedules` entry exists for a date but a matching `availability_rules` entry exists for that `day_of_week`
- **THEN** the calendar endpoint returns a block with `type="rule"` for that date

### Requirement: AvailabilityService.list_calendar_blocks resolves schedule for a date range
`AvailabilityService` SHALL expose `list_calendar_blocks(from_date: date, to_date: date, employee_id: str | None = None) -> list[CalendarBlock]`. For each employee (or the specified employee) and each date in the range, the method SHALL apply resolution in this order:
1. If an `AvailabilityOverride` exists for `(employee_id, date)`, emit that block (with `type="override"`).
2. Else if one or more `EmployeeSchedule` entries exist for `(employee_id, date)`, emit those (with `type="schedule"`).
3. Else if one or more `AvailabilityRule` entries exist for the `day_of_week`, emit those (with `type="rule"`).
4. If none of the above produce entries for a date, no block is emitted for that date.

The result SHALL be ordered by `(date, employee_id, start_time)`.

#### Scenario: Override takes precedence over schedule
- **WHEN** both an `AvailabilityOverride` and an `EmployeeSchedule` exist for `emp-1` on 2026-06-03
- **THEN** `list_calendar_blocks` returns one block with `type="override"` and does not include the schedule block

#### Scenario: Schedule takes precedence over recurring rule
- **WHEN** an `EmployeeSchedule` exists for `emp-1` on 2026-06-04 and a matching `AvailabilityRule` exists for that weekday
- **THEN** `list_calendar_blocks` returns the block with `type="schedule"` only

#### Scenario: Recurring rule used as fallback
- **WHEN** no override and no concrete schedule exist for `emp-1` on 2026-06-05 (a Thursday) but a rule exists for `day_of_week=3`
- **THEN** `list_calendar_blocks` returns a block with `type="rule"`

#### Scenario: Date with no entries produces no block
- **WHEN** no override, schedule, or rule matches for a date
- **THEN** no block is emitted for that date

### Requirement: FullCalendar-based admin schedule calendar UI
The admin availability page SHALL include a calendar tab rendered using FullCalendar with `dayGridPlugin` (month view), `timeGridPlugin` (week and day views), and `interactionPlugin`. The calendar SHALL default to the week view.

The component SHALL:
- Fetch `GET /availability/calendar?from=DATE&to=DATE` on mount and whenever the view range or employee filter changes
- Render `type="schedule"` and `type="rule"` blocks as background events (colored by employee)
- Render `type="override"` blocks distinctly: day-off overrides in a muted/strikethrough style; partial-window overrides in a warning colour
- Show a tooltip/popover on event click with: employee name, date, time window, type, and notes
- Include an employee filter dropdown (single-select with an "All employees" option)
- Adjust the calendar query date range as the user navigates between months/weeks/days

#### Scenario: Calendar loads and displays blocks for the current week
- **WHEN** the admin navigates to the Availability → Calendar tab
- **THEN** the calendar renders the current week and shows availability blocks for all employees

#### Scenario: Employee filter narrows displayed blocks
- **WHEN** the user selects a specific employee in the filter dropdown
- **THEN** only that employee's blocks are shown and the calendar API is re-fetched with `employee_id`

#### Scenario: Day-off override renders distinctly from working blocks
- **WHEN** a day-off override exists for an employee on a given day
- **THEN** the calendar shows that day with a visually distinct style (muted/strikethrough) compared to normal working blocks

#### Scenario: Navigating to a different week re-fetches data
- **WHEN** the user clicks "next week" or "previous week" in the calendar
- **THEN** `GET /availability/calendar` is called with the updated `from`/`to` range and new blocks are rendered

### Requirement: FullCalendar and plugins added as frontend dependencies
The `frontend/package.json` SHALL include `@fullcalendar/core`, `@fullcalendar/react`, `@fullcalendar/daygrid`, `@fullcalendar/timegrid`, and `@fullcalendar/interaction` as direct dependencies.

#### Scenario: FullCalendar renders without build errors
- **WHEN** `npm run build` (or `vite build`) is run after adding FullCalendar dependencies
- **THEN** the build succeeds with no type errors or missing-module errors related to FullCalendar
