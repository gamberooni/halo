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
