## MODIFIED Requirements

### Requirement: AvailabilityService.check_slots applies five-level resolution priority
`AvailabilityService.check_slots(date, employee_id=None, exclude_id=None, outlet_id=None) -> list[TimeSlot]` SHALL resolve availability using the following priority order:

1. **Business closure check** (requires `outlet_id`): If `outlet_id` is provided and a `BusinessClosure` exists for `(outlet_id, date.date())`, return `[]` immediately.
2. **Employee leave check** (requires `employee_id`): If `employee_id` is provided and the employee has a leave record where `from_date <= date.date() <= to_date`, return `[]` immediately.
3. **Override check** (existing): If an `AvailabilityOverride` exists for `(employee_id, date.date())`: if `is_day_off=True` return `[]`; if partial window use that window.
4. **Concrete schedule check** (existing): If `EmployeeSchedule` entries exist for `(employee_id, date.date())`, use those as availability windows.
5. **Recurring rule fallback** (existing): Use `AvailabilityRule` entries for `day_of_week` as the fallback.

When `outlet_id` is `None`, the business closure check is skipped entirely. When `employee_id` is `None`, the leave check, override check, and schedule check are all skipped and only global rules are used.

#### Scenario: Business closure blocks all availability
- **WHEN** a `BusinessClosure` exists for `outlet_id="outlet-1"` on `date=2026-12-25` and `check_slots(date=2026-12-25T00:00:00, employee_id="emp-1", outlet_id="outlet-1")` is called
- **THEN** `[]` is returned without checking leave, overrides, schedules, or rules

#### Scenario: Employee leave blocks availability below closure level
- **WHEN** no closure exists for the outlet on `2026-08-05` but `emp-1` has leave covering that date and `check_slots(date=2026-08-05T00:00:00, employee_id="emp-1", outlet_id="outlet-1")` is called
- **THEN** `[]` is returned after the closure check passes and the leave check fires

#### Scenario: Existing override logic unchanged when no closure or leave
- **WHEN** no closure and no leave apply for `(emp-1, 2026-06-10)` but a day-off override exists for that date and `check_slots(date=2026-06-10T00:00:00, employee_id="emp-1")` is called
- **THEN** `[]` is returned by the override check (existing behaviour preserved)

#### Scenario: No outlet_id skips closure check
- **WHEN** a closure exists for an outlet on `2026-12-25` and `check_slots(date=2026-12-25T00:00:00, employee_id="emp-1")` is called without `outlet_id`
- **THEN** the closure check is skipped and the result is determined by the remaining chain

#### Scenario: No employee_id still works with outlet_id provided
- **WHEN** no closure exists and `check_slots(date=2026-06-10T00:00:00, outlet_id="outlet-1")` is called without `employee_id`
- **THEN** the closure check is performed; if no closure, global rules are used as before

## ADDED Requirements

### Requirement: CalendarBlock type expands to include closure and leave block types
`CalendarBlock.type` and `CalendarBlockType` SHALL expand to `Literal["schedule", "rule", "override", "leave", "closure"]`. Two new source ID fields SHALL be added: `leave_id: str | None = None` and `closure_id: str | None = None`.

#### Scenario: Closure block carries closure_id and type
- **WHEN** `list_calendar_blocks` processes a date with a business closure
- **THEN** the emitted block has `type="closure"`, `is_day_off=True`, and `closure_id` set to the closure's id

#### Scenario: Leave block carries leave_id and type
- **WHEN** `list_calendar_blocks` processes a date where an employee is on leave
- **THEN** the emitted block has `type="leave"`, `is_day_off=True`, and `leave_id` set to the leave record's id

### Requirement: list_calendar_blocks resolves closure and leave blocks for a date range
`AvailabilityService.list_calendar_blocks(from_date, to_date, employee_id=None, outlet_id=None) -> list[CalendarBlock]` SHALL be updated to accept an optional `outlet_id` parameter. For each `(employee_id, date)` pair in the iteration:

1. If `outlet_id` is provided and a closure exists for `(outlet_id, date)`: emit one block with `type="closure"`, `is_day_off=True`, `closure_id=closure.id`, covering all employees on that date; skip individual employee iteration for that date.
2. Else if the employee has a leave record covering `date`: emit one block with `type="leave"`, `is_day_off=True`, `leave_id=leave.id`.
3. Else proceed with the existing override → schedule → rule resolution.

Closure and leave records SHALL be bulk-prefetched for the full date range before the iteration loop (same pattern as overrides and schedules).

#### Scenario: Closure day emits one closure block per employee
- **WHEN** a closure exists for an outlet on 2026-12-25 and `list_calendar_blocks(date(2026,12,25), date(2026,12,25), outlet_id="outlet-1")` is called
- **THEN** one block with `type="closure"` and `is_day_off=True` is returned for each employee at that outlet

#### Scenario: Leave day emits leave block instead of schedule or rule block
- **WHEN** `emp-1` is on leave covering 2026-08-05 and also has a schedule entry for that date and `list_calendar_blocks(date(2026,8,5), date(2026,8,5), employee_id="emp-1")` is called
- **THEN** one block with `type="leave"` is returned, not a schedule block
