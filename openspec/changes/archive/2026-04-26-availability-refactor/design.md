## Context

The `availability_rules` table has an `employee_id` FK column that was added in a previous migration but is never populated or read by the domain layer — `AvailabilityRule` domain model has no `employee_id` field, and `_from_row()` in the DAO silently drops it. There is also no mechanism to associate a rule with specific services. The result is a system where all rules are effectively global, making it impossible to model a realistic multi-employee salon schedule.

The existing DAO already contains `get_employee_rules()` and `get_global_rules()` query methods that filter by `employee_id`, but they are only used by `check_slots()` (the slot-availability checker) — not by `list_all()` or `create()`. No cascade or FK protection exists for service associations yet.

## Goals / Non-Goals

**Goals:**
- Populate `employee_id` end-to-end: domain model → DAO → service → API → frontend
- Introduce `service_ids` association via a new junction table with DB-level cascade
- Keep the existing `check_slots()` availability checking behaviour unchanged
- Admin UI lets staff manage rules per-employee with a service checklist restricted to that employee's assigned services
- Existing global rules (where `employee_id IS NULL`) continue to work without changes

**Non-Goals:**
- Changing how `check_slots()` uses rules to compute free slots (service-aware slot filtering is a future concern)
- Per-rule override of working hours for a single day (exception dates / time-off)
- Any frontend changes outside `AvailabilityPage.tsx`

## Decisions

### D1: New junction table `availability_rule_services` for service scoping

**Decision:** Add a many-to-many junction table `availability_rule_services(rule_id, service_id)` with cascade delete on both FKs, rather than storing service IDs as a JSON column or as a comma-separated string.

**Rationale:** Relational integrity, queryability, and consistency with the existing `employee_services` junction pattern already in the codebase. A JSON column would bypass FK constraints and make it harder to cascade-delete when a service is deactivated.

**Alternative considered:** `service_id` as a single nullable FK on `availability_rules` (one service per rule). Rejected — a rule should be able to cover multiple services (e.g., "Aisha is available for Classic Facial and Brightening Facial on Mondays").

### D2: Service IDs loaded via a separate query in DAO, not a JOIN

**Decision:** `list_all()` first fetches all `AvailabilityRuleORM` rows, then fetches all `AvailabilityRuleService` rows for those rule IDs in a single second query, and assembles the result in Python.

**Rationale:** SQLAlchemy `scalars()` with joined loads returns duplicate rows when joining one-to-many (one rule → many service associations). A separate query is simpler, avoids deduplication logic, and is one extra round-trip at most (bounded by number of rules, not number of service associations).

**Alternative considered:** SQLAlchemy `selectinload` relationship. Viable but requires adding a `relationship()` on the ORM class, which conflicts with the project's convention of keeping ORM classes as plain column mappings without ORM relationships.

### D3: `_from_row()` becomes `_from_row(row, service_ids)` — module-level private function

**Decision:** Keep `_from_row` as a module-level private function but add a `service_ids: list[str]` parameter. The DAO assembles a `dict[rule_id → list[service_id]]` before calling it.

**Rationale:** Consistent with the project's pattern (see `services/dao.py`, `employees/dao.py`) of using module-level `_from_row` helpers rather than methods. Avoids making the DAO responsible for loading associations inside `_from_row`.

### D4: Frontend — employee selector gates the service checklist

**Decision:** The "Add Rule" form renders a service multi-select only after an employee is selected. The checklist is populated from `GET /employees/{id}` (which includes `service_ids`) and filtered against `GET /services?include_inactive=false`. A "Select all / Deselect all" checkbox at the top of the list toggles all services.

**Rationale:** If no employee is selected, there is no meaningful set of services to offer. Global rules (no employee) cannot have service scoping — the UX makes this explicit by hiding the checklist for global rules.

### D5: Global rules have empty `service_ids`

**Decision:** A rule with `employee_id = NULL` (global rule) always has `service_ids = []`. The API accepts `service_ids` on creation but ignores it when `employee_id` is absent. The frontend hides the service checklist for global rules.

**Rationale:** Service scoping only makes sense per-employee. Global rules define broad availability windows and applying service filtering would break the fallback behaviour in `check_slots()`.

## Risks / Trade-offs

- **Existing rules lose `service_ids` context** → All pre-existing rules will have `service_ids = []` after migration. This is acceptable — empty means "all services", consistent with current global behaviour.
- **N+1 concern in DAO** → `list_all()` makes 2 queries regardless of rule count. If rule counts grow large, this is still O(1) queries (not O(N)). Acceptable for the current scale.
- **Frontend fetches employee service list on every employee selection** → Single `GET /employees/{id}` call, negligible cost.
- **`check_slots()` does not filter by `service_ids` yet** → The slot-checking logic ignores service scoping for now. A future change can add `service_id` filtering to `check_slots()` once rule data is populated correctly.

## Migration Plan

1. Generate Alembic migration: creates `availability_rule_services` table with `rule_id` (FK → `availability_rules.id`, CASCADE) and `service_id` (FK → `services.id`, CASCADE), composite PK.
2. Apply migration: `uv run alembic upgrade head`
3. No data backfill required — existing rules get `service_ids = []` automatically (no rows in junction table).
4. Rollback: `uv run alembic downgrade -1` drops the junction table; no data loss on `availability_rules`.

## Open Questions

- None — all decisions are resolved above.
