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
