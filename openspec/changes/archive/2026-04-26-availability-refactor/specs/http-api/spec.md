## MODIFIED Requirements

### Requirement: Availability is managed via REST endpoints
The system SHALL expose the following HTTP endpoints under `/availability`:

- `GET /availability?date=YYYY-MM-DD` — return free time slots for a given date
- `GET /availability/rules` — list all availability rules, each including `employee_id` and `service_ids`
- `POST /availability/rules` — create a new availability rule with optional `employee_id` and `service_ids`
- `DELETE /availability/rules/{id}` — delete an availability rule

`AvailabilityRuleCreate` SHALL accept optional `employee_id: str | None` and `service_ids: list[str] = []` fields. `AvailabilityRuleOut` SHALL include `employee_id: str | None` and `service_ids: list[str]`.

#### Scenario: Check availability for a date
- **WHEN** `GET /availability?date=2026-04-28` is called
- **THEN** the response is HTTP 200 with a JSON array of free slot objects, each with `start` and `end` ISO 8601 strings

#### Scenario: Check availability with no rules configured
- **WHEN** `GET /availability?date=2026-04-28` is called and no availability rules exist for that day
- **THEN** the response is HTTP 200 with an empty array

#### Scenario: List availability rules includes employee and service fields
- **WHEN** `GET /availability/rules` is called
- **THEN** the response is HTTP 200 with a JSON array where each rule object includes `employee_id` (nullable) and `service_ids` (array, possibly empty)

#### Scenario: Create rule with employee and service scope
- **WHEN** `POST /availability/rules` is called with `{ day_of_week, start_time, end_time, employee_id, service_ids }`
- **THEN** the response is HTTP 201 with the created rule including `employee_id` and `service_ids`

#### Scenario: Create global rule without employee or service scope
- **WHEN** `POST /availability/rules` is called with only `{ day_of_week, start_time, end_time }`
- **THEN** the response is HTTP 201 with `employee_id: null` and `service_ids: []`

#### Scenario: Delete availability rule
- **WHEN** `DELETE /availability/rules/{id}` is called for an existing rule
- **THEN** the response is HTTP 204 and all associated service rows in `availability_rule_services` are removed via cascade

#### Scenario: Delete non-existent availability rule
- **WHEN** `DELETE /availability/rules/{id}` is called with an unknown id
- **THEN** the response is HTTP 404
