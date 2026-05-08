## ADDED Requirements

### Requirement: Consecutive same-entity calendar blocks are merged into spanning events
Before mapping API response blocks to FullCalendar events, the `ScheduleCalendar` component SHALL group blocks by a merge key of `(employee_id, type, entity_id)` where `entity_id` is `leave_id` for leave blocks, `closure_id` for closure blocks, and `notes` for all other day-off blocks. Within each group, consecutive dates (where `date[n+1] = date[n] + 1 day`) SHALL be merged into a single FullCalendar event with `start = first_date` and `end = last_date + 1 day` (FullCalendar exclusive-end convention). Non-consecutive dates in the same group SHALL produce separate events.

#### Scenario: Five-day leave merges into one banner
- **WHEN** the API returns five `leave` blocks for the same `leave_id` on Mon–Fri of the same week
- **THEN** a single FullCalendar allDay event spanning Mon to Sat (exclusive end) is rendered

#### Scenario: Non-consecutive leave days produce separate events
- **WHEN** the API returns leave blocks for Mon, Tue, Thu (Wed missing) for the same `leave_id`
- **THEN** two FullCalendar events are produced: Mon–Wed and Thu–Fri (each a separate run)

#### Scenario: Multi-day closure merges into one banner
- **WHEN** the API returns three `closure` blocks for the same `closure_id` on three consecutive dates
- **THEN** a single FullCalendar allDay event spanning all three days is rendered

#### Scenario: Blocks for different employees are never merged
- **WHEN** employee A and employee B both have leave on the same dates with different leave_ids
- **THEN** two separate FullCalendar events are produced (one per employee)

### Requirement: Merged spanning events retain correct interaction behaviour
Merged multi-day leave events SHALL retain their click-to-delete handler (using the shared `leave_id`). Merged multi-day closure events SHALL retain their informational-only click handler (no delete). Working hour background events (`type = "schedule"` or `"rule"`, `is_day_off = false`) SHALL NOT be merged across days — each day's working block is independent.

#### Scenario: Clicking a merged leave banner prompts deletion
- **WHEN** the user clicks a merged 5-day leave banner
- **THEN** a confirmation dialog shows the employee name, leave type, and full date range (first date to last date); confirming calls `DELETE /employees/{employee_id}/leave/{leave_id}`

#### Scenario: Working blocks are not merged
- **WHEN** an employee has identical working hours Mon–Fri (5 rule blocks)
- **THEN** each day renders as a separate background event (not merged)
