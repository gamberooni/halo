## MODIFIED Requirements

### Requirement: New ORM classes for conversations, messages, and users
The system SHALL add to `booking_agent.infrastructure.orm`:

- `Conversation(BaseEntityMixin, Base)`: `id`, `customer_id` (FK → customers), `platform` (String, NOT NULL), `platform_conversation_id` (String, nullable), with a UNIQUE constraint on `(platform, platform_conversation_id)` where `platform_conversation_id IS NOT NULL`
- `Message(Base)`: `id`, `conversation_id` (FK → conversations), `role` (String, NOT NULL), `content` (Text, NOT NULL), `created_at` (server_default=now()); no `updated_at` — messages are immutable; no `BaseEntityMixin`
- `User(BaseEntityMixin, Base)`: `id`, `email` (unique, NOT NULL), `password_hash` (NOT NULL), `role` (String, NOT NULL, default `staff`), `employee_id` (FK → employees, nullable)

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
