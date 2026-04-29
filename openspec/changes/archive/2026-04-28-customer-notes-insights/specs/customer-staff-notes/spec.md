## ADDED Requirements

### Requirement: CustomerNote entity stores individual staff notes with author tracking
The system SHALL define a `CustomerNote` Pydantic `BaseModel` in `booking_agent.domain.customers.models` with fields: `id: str`, `customer_id: str`, `author_id: str`, `content: str`, `created_at: datetime`, `updated_at: datetime`. The model SHALL expose a `new(customer_id, author_id, content)` classmethod and a `to_orm()` method.

#### Scenario: Create staff note
- **WHEN** `CustomerNote.new("c1", "u1", "VIP customer — always accommodate")` is called
- **THEN** a `CustomerNote` with a unique id and the given fields is returned

### Requirement: CustomerNoteDAO persists individual staff notes
The system SHALL define a `CustomerNoteDAO(@dataclass, session: AsyncSession)` in `booking_agent.domain.customers.dao` (or a dedicated module) with methods: `create(note) -> CustomerNote`, `get_by_id(note_id) -> CustomerNote | None`, `list_by_customer(customer_id) -> list[CustomerNote]`, `update(note) -> CustomerNote`, `delete(note_id) -> bool`. Notes SHALL be returned ordered by `created_at` descending (newest first).

#### Scenario: Create and list notes
- **WHEN** two notes are created for customer "c1" and `list_by_customer("c1")` is called
- **THEN** both notes are returned with the newest first

#### Scenario: Update note content
- **WHEN** a note's content is updated via `update()`
- **THEN** the note's `content` and `updated_at` fields are changed

#### Scenario: Delete note
- **WHEN** `delete(note_id)` is called for an existing note
- **THEN** the note is removed from the database and `True` is returned

#### Scenario: Delete non-existent note
- **WHEN** `delete("nonexistent")` is called
- **THEN** `False` is returned and no error is raised

### Requirement: CustomerService exposes staff note CRUD
The system SHALL add the following methods to `CustomerService` in `booking_agent.domain.customers.service`: `add_note(customer_id, author_id, content) -> CustomerNote`, `list_notes(customer_id) -> list[CustomerNote]`, `update_note(note_id, content) -> CustomerNote`, `delete_note(note_id) -> bool`. `add_note` SHALL validate that the customer exists (raise `ValueError` if not). `update_note` and `delete_note` SHALL raise `ValueError` if the note is not found.

#### Scenario: Add note to non-existent customer
- **WHEN** `add_note("nonexistent", "u1", "note")` is called
- **THEN** `ValueError` is raised

#### Scenario: Update non-existent note
- **WHEN** `update_note("nonexistent", "text")` is called
- **THEN** `ValueError` is raised

### Requirement: Staff notes API endpoints support full CRUD
The API SHALL expose the following endpoints:
- `GET /customers/{customer_id}/notes` — returns list of `CustomerNoteOut` ordered newest first
- `POST /customers/{customer_id}/notes` (201) — creates a note with body `CustomerNoteCreate(content)`, author derived from authenticated user
- `PATCH /customers/{customer_id}/notes/{note_id}` — updates note content
- `DELETE /customers/{customer_id}/notes/{note_id}` (204) — deletes the note

`CustomerNoteOut` SHALL include: `id`, `customer_id`, `content`, `author_name` (resolved from users table), `created_at`, `updated_at`.

#### Scenario: Create note via API
- **WHEN** `POST /customers/c1/notes` with body `{"content": "VIP customer"}` is called by an authenticated admin
- **THEN** a note is created with the admin as author and the response includes `author_name`

#### Scenario: List notes returns author names
- **WHEN** `GET /customers/c1/notes` is called and two notes exist by different authors
- **THEN** each note's `author_name` is resolved and returned

#### Scenario: Delete note via API
- **WHEN** `DELETE /customers/c1/notes/n1` is called
- **THEN** the note is deleted and 204 is returned
