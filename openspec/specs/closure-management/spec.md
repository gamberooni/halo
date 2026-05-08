## ADDED Requirements

### Requirement: business_closures stores date ranges instead of a single date
The system SHALL migrate the `business_closures` table to replace the single `date` column with `from_date DATE NOT NULL` and `to_date DATE NOT NULL`. Existing rows SHALL be migrated by setting `from_date = date` and `to_date = date`. The unique constraint `uq_business_closures_outlet_date` SHALL be dropped; overlapping date ranges for the same outlet are permitted (e.g., two named holidays within the same week).

#### Scenario: Closure spans multiple days
- **WHEN** a closure is created with `from_date = "2026-12-25"` and `to_date = "2026-12-26"`
- **THEN** a single row is stored covering both dates

#### Scenario: Two closures can overlap for the same outlet
- **WHEN** closure A covers `2026-12-24–2026-12-26` and closure B covers `2026-12-25–2026-12-31` for the same outlet
- **THEN** both rows are stored without error

### Requirement: Closure DAO queries use date-range overlap
The `BusinessClosureDAO` SHALL filter closures using the overlap condition `from_date <= :to_date AND to_date >= :from_date` instead of `date = :date` for both listing and calendar resolution. The `ClosureCreate` DTO SHALL accept `from_date` and `to_date` instead of `date`.

#### Scenario: List closures overlapping a range
- **WHEN** `list_for_outlet(outlet_id="o1", from_date="2026-12-24", to_date="2026-12-26")` is called
- **THEN** all closures where `from_date <= 2026-12-26 AND to_date >= 2026-12-24` are returned

#### Scenario: Calendar lookup uses range overlap
- **WHEN** the availability calendar service checks if `2026-12-25` is a closure day for outlet `"o1"`
- **THEN** it queries `from_date <= '2026-12-25' AND to_date >= '2026-12-25'` and finds the matching closure

### Requirement: Dedicated closures admin page at /admin/closures
The system SHALL provide a `ClosuresPage` at `/admin/closures` accessible only to `admin` users. It SHALL display a table of all closures across all outlets with columns: Outlet, Name, From, To, Type, and Actions (Edit, Delete). An outlet filter dropdown SHALL allow narrowing to a single outlet. A "Add Closure" button SHALL open a Sheet form with fields: outlet selector (required), name (required), from_date (date picker, required), to_date (date picker, required, must be ≥ from_date), closure type (public_holiday / planned_closure), and notes (optional). Editing an existing closure SHALL pre-populate the same Sheet form.

#### Scenario: Create a multi-day closure
- **WHEN** the admin fills in the closure form with `from_date = 2026-12-25`, `to_date = 2026-12-27`, name = "Christmas", type = "public_holiday" and submits
- **THEN** `POST /outlets/{outlet_id}/closures` is called with `{ from_date, to_date, name, closure_type, notes }` and the new closure appears in the table

#### Scenario: to_date before from_date shows validation error
- **WHEN** the admin sets `to_date` earlier than `from_date`
- **THEN** the form shows an inline validation error and the submit button is disabled

#### Scenario: Delete closure shows confirmation
- **WHEN** the admin clicks Delete on a closure row
- **THEN** a confirmation dialog is shown; confirming calls `DELETE /outlets/{outlet_id}/closures/{closure_id}` and the row is removed

### Requirement: Outlet detail sheet no longer contains the closures section
The `OutletsPage` outlet detail Sheet SHALL have its Closures section removed. The Sheet SHALL only show outlet info, assigned employees, and assignment management. A link or button MAY be shown directing admins to the dedicated `/admin/closures` page for closure management.

#### Scenario: Outlet detail sheet has no closures section
- **WHEN** an admin opens the outlet detail Sheet
- **THEN** no "Closures" heading, add closure form, or closure list is rendered

### Requirement: ALL_TABLES constants updated after closure migration
After the `business_closures` migration, the `_ALL_TABLES` constant in `tests/conftest.py` and `ALL_TABLES` in `tests/integration/conftest.py` SHALL include `business_closures` (it was already present; the column change does not affect this). No new tables are added by this migration.

#### Scenario: Test suite truncates business_closures correctly
- **WHEN** the test teardown fixture runs TRUNCATE
- **THEN** `business_closures` is included and truncated without error
