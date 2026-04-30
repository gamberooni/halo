## ADDED Requirements

### Requirement: System provides a repository interface for appointments
The system SHALL define an AppointmentRepository with methods: create, get_by_id, list_by_date_range, update, and cancel. All methods SHALL operate on the Appointment data model.

#### Scenario: Create and retrieve an appointment
- **WHEN** an appointment is created via the repository and then retrieved by id
- **THEN** the returned appointment matches the original data

#### Scenario: List appointments by date range
- **WHEN** querying appointments from 2026-04-01 to 2026-04-30
- **THEN** only appointments with start_time in that range are returned

### Requirement: System provides a repository interface for availability rules
The system SHALL define an AvailabilityRuleRepository with methods: create, list_all, get_by_day_of_week, and delete. All methods SHALL operate on the AvailabilityRule data model.

#### Scenario: Store and query rules by day
- **WHEN** availability rules are created for Monday 09:00–17:00 and Monday 13:00–15:00
- **THEN** querying by Monday returns both rules

### Requirement: Storage backend uses SQLite
The system SHALL implement the repository interfaces using SQLite via Python's stdlib `sqlite3` module. The database file path SHALL be configurable.

#### Scenario: Database initialized on first run
- **WHEN** the storage layer is initialized with a new database path
- **THEN** the tables (appointments, availability_rules) are created with the correct schema

#### Scenario: Data persists across sessions
- **WHEN** an appointment is created in one CLI session and a new session starts
- **THEN** the appointment is still retrievable from the database

### Requirement: Database schema supports the appointment and availability rule models
The `appointments` table SHALL have columns: id (text, primary key), title (text), description (text, nullable), start_time (text, ISO format), end_time (text, ISO format), status (text), created_at (text, ISO format). The `availability_rules` table SHALL have columns: id (text, primary key), day_of_week (integer, 0–6), start_time (text, HH:MM), end_time (text, HH:MM).

#### Scenario: Schema creation on startup
- **WHEN** the database is initialized
- **THEN** both tables exist with the specified columns and types

---

## MODIFIED Requirements

### Requirement: New tables for employees, customers, services, and employee_services
The system SHALL add the following tables via Alembic migration:

- `employees`: `id` (PK), `name`, `email` (unique), `phone` (nullable), `is_active` (boolean, NOT NULL, DEFAULT true), `created_at`, `updated_at`
- `customers`: `id` (PK), `name`, `email` (unique), `phone` (nullable), `notes` (nullable), `is_active` (boolean, NOT NULL, DEFAULT true), `created_at`, `updated_at`
- `services`: `id` (PK), `name`, `description` (nullable), `duration_minutes` (integer, > 0), `is_active` (boolean, NOT NULL, DEFAULT true), `created_at`, `updated_at`
- `employee_services`: `employee_id` (FK → employees, CASCADE), `service_id` (FK → services, CASCADE), composite PK

All new tables SHALL use `BaseEntityMixin` for `created_at`/`updated_at` where applicable.

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run on a fresh DB
- **THEN** all new tables exist with correct columns, constraints, and foreign keys

### Requirement: appointments table gains nullable FK columns
The `appointments` table SHALL gain three nullable columns: `employee_id` (FK → employees), `customer_id` (FK → customers), `service_id` (FK → services, SET NULL on delete). These are nullable for migration compatibility with existing data.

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

### Requirement: New ORM classes for conversations, messages, and users
The system SHALL add to `booking_agent.infrastructure.orm`:

- `Conversation(BaseEntityMixin, Base)`: `id`, `customer_id` (FK → customers), `platform` (String, NOT NULL), `platform_conversation_id` (String, nullable), `status` (String, NOT NULL, DEFAULT `active`), `handover_summary` (Text, nullable), with a UNIQUE constraint on `(platform, platform_conversation_id)`
- `Message(Base)`: `id`, `conversation_id` (FK → conversations), `role` (String, NOT NULL), `content` (Text, NOT NULL), `created_at` (server_default=now()); no `updated_at` — messages are immutable; no `BaseEntityMixin`
- `User(BaseEntityMixin, Base)`: `id`, `email` (unique, NOT NULL), `password_hash` (NOT NULL), `role` (String, NOT NULL, DEFAULT `staff`), `employee_id` (FK → employees, SET NULL on delete, nullable)

#### Scenario: Migration applies cleanly
- **WHEN** `alembic upgrade head` is run
- **THEN** `conversations`, `messages`, and `users` tables exist with correct columns, constraints, and foreign keys

### Requirement: conversations and messages tables use platform string columns
The `platform` column on `conversations` SHALL be a plain `VARCHAR` (not a PostgreSQL enum type) to remain compatible with future platform additions without requiring a DB migration. Valid values are enforced at the application level via the `Platform` Python enum.

### Requirement: employees table gains optional user_id FK
The `employees` table SHALL gain a nullable `user_id` column (FK → users, SET NULL on user delete). A single Alembic migration covers all new tables and this column addition.

#### Scenario: Employee without user account
- **WHEN** an employee record has `user_id = NULL`
- **THEN** the employee exists normally and the NULL is valid

#### Scenario: Employee linked to user account
- **WHEN** an employee record has a valid `user_id`
- **THEN** the employee is linked to a login account
