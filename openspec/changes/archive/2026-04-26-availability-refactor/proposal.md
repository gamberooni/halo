## Why

The current availability system treats all rules as global — the `employee_id` FK on `availability_rules` exists in the DB schema but is never read by the domain model, so every rule applies to every employee regardless of their actual schedule. There is also no concept of service scoping, meaning a rule cannot express "Mei Lin is available for Anti-Aging Facials on Monday 10:00–13:00 but only offers LED Light Therapy on Fridays." This makes the system unfit for a multi-employee salon where staff have different working hours and service specialties.

## What Changes

- Add `employee_id: str | None` to the `AvailabilityRule` domain model (currently silently ignored)
- Add `service_ids: list[str]` to `AvailabilityRule` to scope a rule to specific services
- New `availability_rule_services` junction table (`rule_id` → `availability_rules`, `service_id` → `services`, both CASCADE on delete)
- Alembic migration for the new junction table
- Updated `AvailabilityRuleDAO`: populate `employee_id` and `service_ids` from DB; insert junction rows on create; bulk-load associations on list
- Updated `AvailabilityService.add_rule()` to accept `employee_id` and `service_ids`
- Updated `GET /availability/rules` response to include `employee_id` and `service_ids`
- Updated `POST /availability/rules` request to accept `employee_id` and `service_ids`
- Redesigned `AvailabilityPage.tsx`: employee selector drives which rules are shown; add-rule form shows only services assigned to the selected employee with a select/deselect-all checkbox

## Capabilities

### New Capabilities
- `employee-availability`: Per-employee availability rules with optional service scoping — includes the `availability_rule_services` junction table, updated domain model, DAO, service layer, API, and admin UI

### Modified Capabilities
- `http-api`: `POST /availability/rules` gains `employee_id` and `service_ids` fields; `GET /availability/rules` response includes same fields
- `admin-dashboard`: Availability page redesigned to manage per-employee rules with service checkboxes

## Impact

- **Backend**: `infrastructure/orm.py`, `domain/availability/models.py`, `domain/availability/dao.py`, `domain/availability/service.py`, `api/models/availability.py`, `api/routes/availability.py`
- **Database**: New `availability_rule_services` junction table; no changes to existing `availability_rules` columns (additive only)
- **Frontend**: `frontend/src/pages/admin/availability/AvailabilityPage.tsx`
- **Migrations**: One new Alembic migration
- **Tests**: Existing availability tests remain valid; new tests needed for employee-scoped and service-scoped rule creation
