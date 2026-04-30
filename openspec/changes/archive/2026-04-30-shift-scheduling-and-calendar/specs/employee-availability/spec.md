## MODIFIED Requirements

### Requirement: AvailabilityService.check_slots applies three-level resolution priority
`AvailabilityService.check_slots(date, employee_id=None, exclude_id=None) -> list[TimeSlot]` SHALL resolve availability using the following priority order for the given date and employee:

1. **Override check**: If an `AvailabilityOverride` exists for `(employee_id, date)`:
   - If `is_day_off=True`, return `[]` immediately (employee is unavailable for the entire day).
   - If `is_day_off=False`, use the override's `start_time`/`end_time` as the sole availability window and proceed to subtract confirmed appointments within that window.
2. **Concrete schedule check**: If one or more `EmployeeSchedule` entries exist for `(employee_id, date)`, use those entries as the availability windows and subtract confirmed appointments.
3. **Recurring rule fallback**: If neither override nor concrete schedule is found, fall back to the existing `AvailabilityRule` lookup by `day_of_week` (current behaviour, unchanged).

When `employee_id` is `None`, only the recurring-rule fallback (global rules) applies; the override and schedule checks are skipped.

#### Scenario: Day-off override returns empty slots
- **WHEN** `check_slots(date=date(2026, 6, 3), employee_id="emp-1")` is called and a day-off override exists for that pair
- **THEN** `[]` is returned regardless of any schedules or rules for that date

#### Scenario: Partial-window override replaces schedule and rule windows
- **WHEN** a partial-window override (`start_time="13:00"`, `end_time="17:00"`) exists for `emp-1` on 2026-06-04
- **THEN** `check_slots` uses only `13:00–17:00` as the availability window (minus any booked appointments in that window)

#### Scenario: Concrete schedule supersedes recurring rule
- **WHEN** an `EmployeeSchedule` entry exists for `emp-1` on 2026-06-05 with `start_time="10:00"`, `end_time="14:00"` and a recurring `AvailabilityRule` for that weekday has `start_time="09:00"`, `end_time="18:00"`
- **THEN** `check_slots` returns slots derived from `10:00–14:00` only

#### Scenario: Recurring rule used when no schedule or override exists
- **WHEN** no override and no concrete schedule exist for `emp-1` on 2026-06-06 and a recurring rule exists for that weekday
- **THEN** `check_slots` returns slots derived from the recurring rule window (existing behaviour preserved)

#### Scenario: check_slots with no employee_id skips override and schedule checks
- **WHEN** `check_slots(date=date(2026, 6, 6), employee_id=None)` is called
- **THEN** only global `AvailabilityRule` entries for that `day_of_week` are used (overrides and schedules are not queried)
