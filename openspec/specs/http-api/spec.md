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

### Requirement: FastAPI app hosts a shared booking agent on app.state
The `create_app()` lifespan SHALL construct a single `Agent` instance via `create_agent(...)` using settings and store it on `app.state.agent`. WebSocket handlers and the REST chat endpoint SHALL retrieve it via `request.app.state.agent`.

#### Scenario: Agent available on app state
- **WHEN** `create_app()` is called and the lifespan starts
- **THEN** `app.state.agent` is a configured `Agent[BookingDeps, str]` instance

### Requirement: FastAPI app serves the frontend as static files
`create_app()` SHALL serve the built frontend from `frontend/dist/`. Requests to `/chat` or `/chat.html` SHALL serve the chat entry point. All other unmatched paths SHALL serve `index.html` (admin SPA fallback). Static asset files (JS, CSS) SHALL be served directly from disk.

#### Scenario: Chat UI served at /chat
- **WHEN** a GET request is made to `/chat`
- **THEN** the response is the `chat.html` entry point HTML

#### Scenario: SPA deep-link fallback
- **WHEN** a GET request is made to `/admin/appointments` (a React Router path)
- **THEN** the response is `index.html` so the SPA can handle routing client-side

### Requirement: FastAPI app includes chat, auth, and WebSocket routers
`create_app()` SHALL include routers for:
- `api/routes/chat.py` — REST chat endpoints under `/chat`
- `api/routes/auth.py` — auth endpoints under `/auth`
- `api/routes/notifications.py` — SSE notifications under `/admin/notifications`
- `api/ws/chat.py` — WebSocket route at `/ws/chat/{conversation_id}`

### Requirement: Auth settings added to application configuration
`settings.py` SHALL gain an `auth` section (nested `BaseModel`) with: `secret_key: str`, `algorithm: str = "HS256"`, `access_token_expire_minutes: int = 15`, `refresh_token_expire_days: int = 7`. These SHALL be configurable via `BOOKING_AGENT__AUTH__SECRET_KEY` etc.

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
- `GET /availability/rules` — list all availability rules, each including `employee_id` and `service_ids`
- `POST /availability/rules` — create a new availability rule with optional `employee_id` and `service_ids`
- `DELETE /availability/rules/{id}` — delete an availability rule

`AvailabilityRuleCreate` SHALL accept optional `employee_id: str | None` and `service_ids: list[str] = []`. `AvailabilityRuleOut` SHALL include `employee_id: str | None` and `service_ids: list[str]`. `POST /availability/rules` SHALL return HTTP 409 if a rule with the same `(employee_id, day_of_week, start_time, end_time)` already exists.

#### Scenario: Check availability for a date
- **WHEN** `GET /availability?date=2026-04-28` is called
- **THEN** the response is HTTP 200 with a JSON array of free slot objects, each with `start` and `end` ISO 8601 strings

#### Scenario: Check availability with no rules configured
- **WHEN** `GET /availability?date=2026-04-28` is called and no availability rules exist for that day
- **THEN** the response is HTTP 200 with an empty array

#### Scenario: List availability rules includes employee and service fields
- **WHEN** `GET /availability/rules` is called
- **THEN** the response is HTTP 200 with a JSON array where each rule includes `employee_id` (nullable) and `service_ids` (array, possibly empty)

#### Scenario: Create rule with employee and service scope
- **WHEN** `POST /availability/rules` is called with `{ day_of_week, start_time, end_time, employee_id, service_ids }`
- **THEN** the response is HTTP 201 with the created rule including `employee_id` and `service_ids`

#### Scenario: Create global rule without employee or service scope
- **WHEN** `POST /availability/rules` is called with only `{ day_of_week, start_time, end_time }`
- **THEN** the response is HTTP 201 with `employee_id: null` and `service_ids: []`

#### Scenario: Duplicate rule returns 409
- **WHEN** `POST /availability/rules` is called with the same `employee_id`, `day_of_week`, `start_time`, and `end_time` as an existing rule
- **THEN** the response is HTTP 409

#### Scenario: Delete availability rule
- **WHEN** `DELETE /availability/rules/{id}` is called for an existing rule
- **THEN** the response is HTTP 204 and all associated `availability_rule_services` rows are removed via cascade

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

---

## MODIFIED Requirements

### Requirement: Employee CRUD endpoints
The system SHALL expose REST endpoints under `/employees`:
- `GET /employees` — list all employees (active by default; `?include_inactive=true` to include inactive)
- `POST /employees` — create an employee; returns 201
- `GET /employees/{id}` — get employee by id; 404 if not found
- `PATCH /employees/{id}` — update name/email/phone; 404 if not found
- `DELETE /employees/{id}` — soft-deactivate employee (`is_active=false`); 404 if not found
- `POST /employees/{id}/reactivate` — reactivate a deactivated employee
- `POST /employees/{id}/services/{service_id}` — assign service to employee; 204
- `DELETE /employees/{id}/services/{service_id}` — unassign service; 204

#### Scenario: Create employee returns 201
- **WHEN** `POST /employees` is called with valid name and email
- **THEN** HTTP 201 with employee JSON is returned

#### Scenario: Assign non-existent service returns 404
- **WHEN** `POST /employees/{id}/services/nonexistent` is called
- **THEN** HTTP 404 is returned

#### Scenario: Deactivate is soft delete
- **WHEN** `DELETE /employees/{id}` is called
- **THEN** the employee record remains in DB with `is_active=false`

### Requirement: Customer CRUD endpoints
The system SHALL expose the following REST endpoints under `/customers`:

- `GET /customers` — list all customers (active by default; `?include_inactive=true` to include inactive; `?email=` to filter by email)
- `POST /customers` — create a customer; 201 on success, 409 if email already exists
- `GET /customers/{id}` — get by id; 404 if not found
- `PATCH /customers/{id}` — update; accepts optional `preferred_channel: Platform | None` and `clear_preferred_channel: bool`; 404 if not found
- `DELETE /customers/{id}` — soft-deactivate; 404 if not found
- `POST /customers/{id}/reactivate` — reactivate

`CustomerOut` SHALL include `preferred_channel: Platform | None` and `preferred_channel_manual: bool`.

### Requirement: Service catalog endpoints
The system SHALL expose REST endpoints under `/services`:
- `GET /services` — list all services (active by default; `?include_inactive=true`)
- `POST /services` — create a service; returns 201
- `GET /services/{id}` — get by id; 404 if not found
- `GET /services/{id}/impact` — return employees and non-cancelled appointments that reference this service
- `PATCH /services/{id}` — update; 404 if not found
- `DELETE /services/{id}` — soft-deactivate (`is_active=false`); 404 if not found
- `POST /services/{id}/reactivate` — reactivate

### Requirement: Smart booking endpoint
The system SHALL expose `GET /bookings/available` with query parameters `service_id` and `date` (ISO 8601). It SHALL return a list of `EmployeeAvailabilityOut` objects, each with `employee` and `slots` fields.

#### Scenario: Returns eligible employees with slots
- **WHEN** `GET /bookings/available?service_id=s1&date=2026-04-28` is called
- **THEN** HTTP 200 with list of employees who can deliver the service and their free slots on that date

#### Scenario: Unknown service returns 404
- **WHEN** `GET /bookings/available?service_id=nonexistent&date=2026-04-28` is called
- **THEN** HTTP 404

### Requirement: POST /appointments gains optional employee, customer, service fields
The existing `POST /appointments` endpoint SHALL accept optional `employee_id`, `customer_id`, and `service_id` fields. When `employee_id` is present, conflict checking is employee-scoped.

### Requirement: GET /appointments response includes employee, customer, service references and supports filtering
`AppointmentOut` SHALL include `employee_id`, `customer_id`, and `service_id` fields (nullable strings). `GET /appointments` SHALL accept optional `employee_id`, `customer_id`, and `service_id` query parameters to filter results.

### Requirement: Existing REST API routes require JWT authentication for admin use
All booking API routes SHALL require a valid `Authorization: Bearer` token. A `get_current_user` FastAPI dependency validates the token. Admin-only routes additionally use a `require_admin` dependency that checks `user.role == UserRole.ADMIN`.

---

## ADDED Requirements

### Requirement: Blast endpoints allow staff to create, manage, and dispatch blasts
The system SHALL expose the following REST endpoints under `/blasts` requiring `require_staff` authentication:

- `POST /blasts` — create a blast (draft or immediate dispatch); returns 201 (draft) or 202 (dispatched)
- `PATCH /blasts/{id}` — update a draft blast; returns 200 or 409 if blast is not in `draft` status
- `POST /blasts/{id}/send` — dispatch a draft blast; returns 202 or 409 if blast is not in `draft` status
- `GET /blasts` — list blasts ordered by `created_at` desc; supports `?limit=50&status=draft`
- `GET /blasts/{id}` — get blast detail including recipients with analytics fields and summary stats
- `POST /blasts/media` — upload a media file; returns `media_url` and `media_id`; returns 503 if storage is not configured

#### Scenario: Create blast as draft returns 201
- **WHEN** `POST /blasts` is called with `draft=true`
- **THEN** the response is HTTP 201 with a `BlastOut` body containing `status=draft` and no DBOS workflow is enqueued

#### Scenario: Create blast for immediate dispatch returns 202
- **WHEN** `POST /blasts` is called with `draft=false` (default) and valid platform, message_type, recipient criteria
- **THEN** the response is HTTP 202 with a `BlastOut` body containing `status=pending` and the DBOS dispatch workflow is enqueued

#### Scenario: Update draft blast
- **WHEN** `PATCH /blasts/{id}` is called on a `draft` blast with updated `message_body`
- **THEN** the response is HTTP 200 with the updated `BlastOut`

#### Scenario: Update non-draft blast returns 409
- **WHEN** `PATCH /blasts/{id}` is called on a blast with `status=pending` or later
- **THEN** the response is HTTP 409 with an error message "Blast is not in draft status"

#### Scenario: Send draft dispatches and returns 202
- **WHEN** `POST /blasts/{id}/send` is called on a `draft` blast
- **THEN** the blast transitions to `pending`, DBOS dispatch workflow is enqueued, response is HTTP 202 with updated `BlastOut`

#### Scenario: Send non-draft blast returns 409
- **WHEN** `POST /blasts/{id}/send` is called on a blast with `status=pending` or later
- **THEN** the response is HTTP 409

#### Scenario: List all blasts
- **WHEN** `GET /blasts` is called
- **THEN** the response is HTTP 200 with a list of `BlastOut` objects ordered by `created_at` desc, including drafts and sent blasts

#### Scenario: List blasts filtered by status
- **WHEN** `GET /blasts?status=draft` is called
- **THEN** the response contains only blasts with `status=draft`

#### Scenario: Blast detail includes recipients and analytics summary
- **WHEN** `GET /blasts/{id}` is called for an existing blast
- **THEN** the response includes `blast`, `recipients` array (each with `meta_message_id`, `delivery_status`, `delivered_at`, `read_at`, `status`, `source`, `error`, `sent_at`), and `analytics` object (`sent_count`, `delivered_count`, `read_count`, `failed_count`, `skipped_count`, `delivered_pct`, `read_pct`)

#### Scenario: Unknown blast returns 404
- **WHEN** `GET /blasts/{id}` is called with a non-existent id
- **THEN** the response is HTTP 404

#### Scenario: Media upload returns media_url and media_id
- **WHEN** `POST /blasts/media` is called with a valid multipart image file
- **THEN** the response is HTTP 200 with `MediaUploadOut` containing `media_url` (S3/GCS URL) and `media_id` (Meta media API ID)

#### Scenario: Media upload returns 503 when storage is not configured
- **WHEN** `POST /blasts/media` is called and `settings.storage` is `None`
- **THEN** the response is HTTP 503 with error "Storage not configured"

### Requirement: Customer opt-out endpoints allow staff to manage per-platform blast opt-outs
The system SHALL expose the following endpoints under `/customers` requiring `require_staff` authentication:

- `POST /customers/{id}/opt-out` — manually mark a customer as opted out for a given platform; body: `{"platform": "whatsapp"}`; returns 204
- `DELETE /customers/{id}/opt-out` — clear a customer's opt-out for a given platform; query: `?platform=whatsapp`; returns 204 or 404 if opt-out does not exist

#### Scenario: Manually opt out a customer
- **WHEN** `POST /customers/{id}/opt-out` is called with `{"platform": "whatsapp"}`
- **THEN** an opt-out record is created and the response is HTTP 204

#### Scenario: Clear opt-out
- **WHEN** `DELETE /customers/{id}/opt-out?platform=whatsapp` is called and an opt-out exists
- **THEN** the opt-out record is deleted and the response is HTTP 204

#### Scenario: Clear non-existent opt-out
- **WHEN** `DELETE /customers/{id}/opt-out?platform=whatsapp` is called and no opt-out exists for that platform
- **THEN** the response is HTTP 404
