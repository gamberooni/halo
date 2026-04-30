## ADDED Requirements

### Requirement: AvailabilityRule domain model carries employee and service scope
The `AvailabilityRule` Pydantic `BaseModel` SHALL include `employee_id: str | None = None` and `service_ids: list[str] = []`. The `new()` classmethod SHALL accept optional `employee_id` and `service_ids` parameters. `to_orm()` SHALL set `employee_id` on the ORM row; service associations are managed separately via the junction table.

#### Scenario: Create employee-scoped rule
- **WHEN** `AvailabilityRule.new(day_of_week=0, start_time="09:00", end_time="13:00", employee_id="emp-1", service_ids=["svc-a", "svc-b"])` is called
- **THEN** a rule with `employee_id="emp-1"` and `service_ids=["svc-a", "svc-b"]` is returned

#### Scenario: Global rule has empty service_ids
- **WHEN** `AvailabilityRule.new(day_of_week=1, start_time="09:00", end_time="18:00")` is called with no `employee_id`
- **THEN** the rule has `employee_id=None` and `service_ids=[]`

### Requirement: availability_rule_services junction table persists service associations
The system SHALL add an `availability_rule_services` table with columns `rule_id` (FK → `availability_rules.id`, `ondelete="CASCADE"`) and `service_id` (FK → `services.id`, `ondelete="CASCADE"`), with a composite primary key `(rule_id, service_id)`. No timestamps are needed.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** the `availability_rule_services` table exists with correct columns, composite PK, and both cascade FKs

#### Scenario: Deleting a rule cascades to its service associations
- **WHEN** an `AvailabilityRule` row is deleted
- **THEN** all corresponding `availability_rule_services` rows are also deleted automatically

#### Scenario: Deactivating a service cascades to its rule associations
- **WHEN** a `services` row is deleted or its FK is dropped
- **THEN** all `availability_rule_services` rows referencing that service are also removed

### Requirement: AvailabilityRuleDAO creates and loads service associations
On `create(rule)`, the DAO SHALL insert one `AvailabilityRuleService` row per entry in `rule.service_ids` after inserting the rule row, within the same transaction. On `list_all()`, the DAO SHALL load all `AvailabilityRuleService` rows for the fetched rule IDs in a single second query and assemble them into a `dict[rule_id, list[service_id]]` before calling `_from_row()`.

The `_from_row(row, service_ids)` helper SHALL accept an explicit `service_ids: list[str]` parameter.

#### Scenario: Rule created with service associations
- **WHEN** `AvailabilityRuleDAO.create(rule)` is called with `rule.service_ids = ["svc-1", "svc-2"]`
- **THEN** two rows exist in `availability_rule_services` for the new rule's id

#### Scenario: list_all returns service_ids per rule
- **WHEN** two rules exist, one with two service associations and one with none
- **THEN** `list_all()` returns both rules with correct `service_ids` populated

#### Scenario: Rule with no services returns empty list
- **WHEN** a rule has no entries in `availability_rule_services`
- **THEN** `list_all()` returns that rule with `service_ids = []`

### Requirement: AvailabilityService.add_rule accepts employee and service scope
`AvailabilityService.add_rule()` SHALL accept optional `employee_id: str | None` and `service_ids: list[str]` parameters and pass them through to `AvailabilityRule.new()` and `AvailabilityRuleDAO.create()`.

#### Scenario: Add employee-scoped rule via service
- **WHEN** `add_rule(day_of_week=0, start_time="10:00", end_time="14:00", employee_id="emp-1", service_ids=["svc-a"])` is called
- **THEN** the created rule has `employee_id="emp-1"` and `service_ids=["svc-a"]`

---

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
