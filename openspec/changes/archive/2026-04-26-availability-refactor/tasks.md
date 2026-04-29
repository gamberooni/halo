## 1. ORM & Database

- [x] 1.1 Add `AvailabilityRuleService` ORM class to `infrastructure/orm.py`: columns `rule_id` (String, FK → `availability_rules.id`, `ondelete="CASCADE"`, primary key) and `service_id` (String, FK → `services.id`, `ondelete="CASCADE"`, primary key); no timestamps, no `BaseEntityMixin`
- [x] 1.2 Run `uv run alembic revision --autogenerate -m "add_availability_rule_services"` and verify the generated migration creates the `availability_rule_services` table with composite PK and both cascade FKs
- [x] 1.3 Run `uv run alembic upgrade head` and confirm the table exists in the DB

## 2. Domain Model

- [x] 2.1 Add `employee_id: str | None = None` and `service_ids: list[str] = []` fields to `AvailabilityRule` in `domain/availability/models.py`
- [x] 2.2 Update `AvailabilityRule.new()` to accept optional `employee_id: str | None = None` and `service_ids: list[str] = []` parameters
- [x] 2.3 Update `AvailabilityRule.to_orm()` to set `employee_id` on the ORM row (service associations are handled separately in the DAO)

## 3. DAO

- [x] 3.1 Update `_from_row(row, service_ids: list[str])` in `domain/availability/dao.py` to accept `service_ids` as an explicit parameter and populate `rule.service_ids`; also populate `rule.employee_id` from `row.employee_id`
- [x] 3.2 Update `AvailabilityRuleDAO.create(rule)`: after inserting the rule row, insert one `AvailabilityRuleService` row per entry in `rule.service_ids` within the same transaction
- [x] 3.3 Update `AvailabilityRuleDAO.list_all()`: after fetching rule rows, fetch all `AvailabilityRuleService` rows for the collected rule IDs in a single second query; build a `dict[rule_id, list[service_id]]`; pass `service_ids` to `_from_row()`
- [x] 3.4 Update `get_employee_rules()` and `get_global_rules()` to also load service associations (same two-query pattern) and pass them to `_from_row()`

## 4. Service Layer

- [x] 4.1 Update `AvailabilityService.add_rule()` in `domain/availability/service.py` to accept `employee_id: str | None = None` and `service_ids: list[str] = []` and pass them to `AvailabilityRule.new()` and `AvailabilityRuleDAO.create()`

## 5. API

- [x] 5.1 Add `employee_id: str | None = None` and `service_ids: list[str] = []` to `AvailabilityRuleCreate` in `api/models/availability.py`
- [x] 5.2 Add `employee_id: str | None` and `service_ids: list[str]` to `AvailabilityRuleOut` in `api/models/availability.py`; update `from_domain()` to populate both fields
- [x] 5.3 Update `create_availability_rule` route in `api/routes/availability.py` to pass `body.employee_id` and `body.service_ids` to `service.add_rule()`

## 6. Frontend

- [x] 6.1 Add state for `employees`, `allServices`, `selectedEmployeeId`, `employeeServices`, and `assignedServiceIds` (Set) to `AvailabilityPage.tsx`; fetch employees and services on mount
- [x] 6.2 Add employee dropdown to the add-rule form: options include "Global" (value `""`) and each active employee by name
- [x] 6.3 On employee selection, fetch `GET /employees/{id}` and resolve the employee's assigned service names from `allServices`; store as `employeeServices`; clear `assignedServiceIds`
- [x] 6.4 Render the service checklist below the time inputs only when a specific employee is selected; each item is a checkbox for one service; master "Select all / Deselect all" checkbox at the top toggles all
- [x] 6.5 Update `handleAdd()` to include `employee_id` (or `null` for global) and `service_ids` (Array from Set) in the `POST /availability/rules` payload
- [x] 6.6 Update the rules table: resolve `employee_id` to employee name for the group header (replace raw UUID truncation); display `service_ids` as comma-separated service names (resolved from `allServices`) in each rule row
- [x] 6.7 Run `npm run build` and verify no TypeScript errors

## 7. Tests

- [x] 7.1 Add test: `AvailabilityRuleDAO.create()` with `service_ids` inserts correct rows in `availability_rule_services`
- [x] 7.2 Add test: `AvailabilityRuleDAO.list_all()` returns `service_ids` populated per rule
- [x] 7.3 Add test: `AvailabilityRuleDAO.list_all()` returns `service_ids = []` for rules with no associations
- [x] 7.4 Add test: `AvailabilityService.add_rule()` with `employee_id` and `service_ids` creates scoped rule end-to-end
- [x] 7.5 Run `uv run pytest` and confirm all tests pass
