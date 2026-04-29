## MODIFIED Requirements

### Requirement: FastAPI app hosts a shared booking agent on app.state
The `create_app()` lifespan SHALL construct a single `Agent` instance via `create_agent(...)` using settings and store it on `app.state.agent`. WebSocket handlers and the REST chat endpoint SHALL retrieve it via `request.app.state.agent`.

#### Scenario: Agent available on app state
- **WHEN** `create_app()` is called and the lifespan starts
- **THEN** `app.state.agent` is a configured `Agent[BookingDeps, str]` instance

### Requirement: FastAPI app serves the frontend as static files
`create_app()` SHALL mount `StaticFiles(directory="frontend/dist")` at `/static`. It SHALL add route handlers for `/chat` and `/admin` that serve the respective HTML entry points from `frontend/dist/`.

#### Scenario: Chat UI served at /chat
- **WHEN** a GET request is made to `/chat`
- **THEN** the response is the `chat.html` entry point HTML

### Requirement: FastAPI app includes chat and auth routers
`create_app()` SHALL include routers for:
- `api/routes/chat.py` — REST chat endpoints under `/chat`
- `api/routes/auth.py` — auth endpoints under `/auth`
- `api/ws/chat.py` — WebSocket route at `/ws/chat/{conversation_id}`

### Requirement: Existing REST API routes are protected with JWT for admin use
All existing booking API routes (`/appointments`, `/employees`, `/services`, `/customers`, `/availability`, `/bookings`) SHALL accept an optional `Authorization: Bearer` header. When present and valid, the current user is available to the handler. When absent, the routes remain publicly accessible (backward compatible — the API was previously unprotected). A separate `require_auth` dependency SHALL be used on routes that mandate authentication.

#### Scenario: Backward-compatible unprotected access
- **WHEN** an existing integration calls `GET /appointments` without an Authorization header
- **THEN** the request succeeds as before (no breaking change)

### Requirement: Auth settings added to application configuration
`settings.py` SHALL gain an `auth` section (nested `BaseModel`) with: `secret_key: str`, `algorithm: str = "HS256"`, `access_token_expire_minutes: int = 15`, `refresh_token_expire_days: int = 7`. These SHALL be configurable via `BOOKING_AGENT__AUTH__SECRET_KEY` etc.
