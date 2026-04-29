## MODIFIED Requirements

### Requirement: New tables for employees, customers, services, and employee_services
The system SHALL add the following tables via Alembic migration:

- `employees`: `id` (PK), `name`, `email` (unique), `phone` (nullable), `created_at`, `updated_at`
- `customers`: `id` (PK), `name`, `email` (unique), `phone` (nullable), `notes` (nullable), `is_active` (boolean, NOT NULL, DEFAULT true), `created_at`, `updated_at`
- `services`: `id` (PK), `name`, `description` (nullable), `duration_minutes` (integer, > 0), `created_at`, `updated_at`
- `employee_services`: `employee_id` (FK → employees), `service_id` (FK → services), composite PK

All new tables SHALL use `BaseEntityMixin` for `created_at`/`updated_at` where applicable.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run on a fresh DB
- **THEN** all new tables exist with correct columns, constraints, and foreign keys

### Requirement: appointments table gains nullable FK columns
The `appointments` table SHALL gain three nullable columns: `employee_id` (FK → employees), `customer_id` (FK → customers), `service_id` (FK → services). These are nullable for migration compatibility with existing data.

#### Scenario: Existing appointments unaffected
- **WHEN** the migration is applied to a DB with existing appointments
- **THEN** existing rows remain intact with NULL values in the new columns

### Requirement: availability_rules table gains nullable employee_id FK
The `availability_rules` table SHALL gain a nullable `employee_id` column (FK → employees). Rules with `employee_id IS NULL` are global; rules with a specific `employee_id` apply to that employee only.

#### Scenario: Existing global rules remain global after migration
- **WHEN** the migration is applied
- **THEN** existing availability rules have `employee_id = NULL` and continue to function as global rules

### Requirement: New ORM classes in infrastructure/orm.py
The system SHALL add `Employee`, `Customer`, `Service`, and `EmployeeService` ORM classes to `booking_agent.infrastructure.orm`, all using `BaseEntityMixin`. `EmployeeService` (junction table) SHALL NOT use `BaseEntityMixin` (no timestamps needed on a junction row).

#### Scenario: ORM classes are importable and map to correct tables
- **WHEN** `Employee`, `Customer`, `Service` are imported from `booking_agent.infrastructure.orm`
- **THEN** they map to `employees`, `customers`, `services` respectively
