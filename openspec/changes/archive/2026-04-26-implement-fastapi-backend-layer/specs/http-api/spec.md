## ADDED Requirements

### Requirement: FastAPI application is created via a factory function
The system SHALL expose a `create_app() -> FastAPI` factory in `booking_agent.api.app` that registers all routers, configures CORS, and sets up a lifespan context manager that opens and closes the database connection.

#### Scenario: App factory returns configured application
- **WHEN** `create_app()` is called
- **THEN** a `FastAPI` instance is returned with all booking and availability routers registered and OpenAPI docs enabled at `/docs`

#### Scenario: Lifespan opens and closes the database
- **WHEN** the FastAPI application starts up
- **THEN** `Database.connect()` is called and the connection is available for the duration of the process
- **WHEN** the application shuts down
- **THEN** `Database.disconnect()` is called

### Requirement: Appointments are managed via REST endpoints
The system SHALL expose the following HTTP endpoints under `/appointments`:

- `POST /appointments` — create a new appointment
- `GET /appointments` — list appointments within a date range
- `DELETE /appointments/{id}` — cancel an appointment

#### Scenario: Create appointment succeeds
- **WHEN** `POST /appointments` is called with valid title, start_time, end_time
- **THEN** the response is HTTP 201 with the created appointment as JSON

#### Scenario: Create appointment with conflict
- **WHEN** `POST /appointments` is called and a time conflict exists
- **THEN** the response is HTTP 409 with a JSON body containing `detail.code = "CONFLICT"` and the conflicting appointment id

#### Scenario: List appointments
- **WHEN** `GET /appointments?start_date=2026-04-01&end_date=2026-04-30` is called
- **THEN** the response is HTTP 200 with a JSON array of appointments ordered by start_time ascending

#### Scenario: Cancel appointment
- **WHEN** `DELETE /appointments/{id}` is called for a confirmed appointment
- **THEN** the response is HTTP 200 with the updated appointment showing status "cancelled"

#### Scenario: Cancel non-existent appointment
- **WHEN** `DELETE /appointments/{id}` is called with an unknown id
- **THEN** the response is HTTP 404

### Requirement: Availability is managed via REST endpoints
The system SHALL expose the following HTTP endpoints under `/availability`:

- `GET /availability?date=YYYY-MM-DD` — return free time slots for a given date
- `GET /availability/rules` — list all availability rules
- `POST /availability/rules` — create a new availability rule
- `DELETE /availability/rules/{id}` — delete an availability rule

#### Scenario: Check availability for a date
- **WHEN** `GET /availability?date=2026-04-28` is called
- **THEN** the response is HTTP 200 with a JSON array of free slot objects, each with `start` and `end` ISO 8601 strings

#### Scenario: Check availability with no rules configured
- **WHEN** `GET /availability?date=2026-04-28` is called and no availability rules exist for that day
- **THEN** the response is HTTP 200 with an empty array

#### Scenario: List availability rules
- **WHEN** `GET /availability/rules` is called
- **THEN** the response is HTTP 200 with a JSON array of all configured availability rule objects

#### Scenario: Create availability rule
- **WHEN** `POST /availability/rules` is called with valid day_of_week, start_time, end_time
- **THEN** the response is HTTP 201 with the created rule as JSON

#### Scenario: Delete availability rule
- **WHEN** `DELETE /availability/rules/{id}` is called for an existing rule
- **THEN** the response is HTTP 204 with no body

#### Scenario: Delete non-existent availability rule
- **WHEN** `DELETE /availability/rules/{id}` is called with an unknown id
- **THEN** the response is HTTP 404

### Requirement: Mutation endpoints support dry-run mode
`POST /appointments` and `DELETE /appointments/{id}` SHALL accept a `?dry_run=false` query parameter (default `false`). When `dry_run=true`, the endpoint SHALL return the preview response with `dry_run: true` in the body and SHALL NOT persist any changes.

#### Scenario: Create appointment in dry-run mode
- **WHEN** `POST /appointments?dry_run=true` is called with valid data
- **THEN** the response is HTTP 200 (not 201) with the appointment preview and `"dry_run": true` in the response body, and no record is written to the database

#### Scenario: Cancel appointment in dry-run mode
- **WHEN** `DELETE /appointments/{id}?dry_run=true` is called for a confirmed appointment
- **THEN** the response is HTTP 200 with the appointment preview showing status "cancelled" and `"dry_run": true`, and the appointment status is unchanged in the database

### Requirement: Domain errors are translated to HTTP errors at the route layer
Route handlers SHALL catch domain exceptions raised by the service layer and translate them to `HTTPException` with appropriate status codes. Business logic SHALL NOT raise `HTTPException` directly.

#### Scenario: Conflict error maps to 409
- **WHEN** the booking service raises `ConflictError`
- **THEN** the route returns HTTP 409 with a structured error body

#### Scenario: Not-found error maps to 404
- **WHEN** the booking service raises `ValueError` for a missing resource
- **THEN** the route returns HTTP 404

### Requirement: OpenAPI documentation is available
The system SHALL serve interactive OpenAPI documentation at `/docs` (Swagger UI) and the raw schema at `/openapi.json`.

#### Scenario: Docs endpoint is reachable
- **WHEN** a GET request is made to `/docs`
- **THEN** the response is HTTP 200 with the Swagger UI HTML
