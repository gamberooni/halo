# API Design Conventions

Standards and patterns governing the FastAPI HTTP API: route structure, validation, error responses, authentication, and pagination.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Route structure

Routes are organized into 17 modules under `src/halo/api/routes/`, each with a corresponding Pydantic models module under `src/halo/api/models/`. Routers are created with a prefix and tags:

```python
router = APIRouter(prefix="/appointments", tags=["appointments"])
```

All routers are mounted under `/api` in `app.py`, so the full path is `/api/appointments`, `/api/employees`, etc.

### Typical CRUD pattern

```python
@router.get("/", response_model=list[AppointmentOut])
async def list_appointments(
    start_date: date = Query(...),
    end_date: date = Query(...),
    outlet_id: str | None = Query(None),
    current_user: User = Depends(require_staff),
    service: AppointmentService = Depends(get_booking_service),
) -> list[AppointmentOut]:
    appointments = await service.list(start=start_date, end=end_date, outlet_id=outlet_id)
    return [AppointmentOut.from_domain(a) for a in appointments]

@router.post("/", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    body: AppointmentCreate,
    dry_run: bool = Query(False),
    current_user: User = Depends(require_staff),
    service: AppointmentService = Depends(get_booking_service),
) -> AppointmentOut:
    appt = await service.create(**body.model_dump(), dry_run=dry_run)
    return AppointmentOut.from_domain(appt, dry_run=dry_run)
```

Key conventions:
- **GET list** → `response_model=list[XxxOut]`, 200 status
- **POST create** → `response_model=XxxOut`, `status_code=201`
- **PATCH update** → `response_model=XxxOut`, 200 status
- **DELETE** → `response_model=XxxOut` (returns the deleted/cancelled object), 200 status
- **Dry-run** → `dry_run: bool = Query(False)` parameter; service skips persistence; returns 200 even for creates

---

## Request validation

Input models are Pydantic `BaseModel` classes in `src/halo/api/models/`. Cross-field validation uses `@model_validator`:

```python
class AppointmentCreate(BaseModel):
    title: str
    start_time: datetime
    end_time: datetime
    description: str | None = None
    employee_id: str | None = None

    @model_validator(mode="after")
    def end_after_start(self) -> AppointmentCreate:
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self
```

FastAPI automatically returns a `422 Unprocessable Entity` with field-level error details for Pydantic validation failures. You do not need to handle these manually.

---

## Response models

Every API endpoint returns a Pydantic `BaseModel` response class (named `XxxOut`). These are distinct from domain models — they are serialization-layer objects that include denormalized display fields (e.g., `customer_name`, `employee_name`) that the domain model does not have.

The canonical pattern is a `@classmethod from_domain()` factory:

```python
class AppointmentOut(BaseModel):
    id: str
    title: str
    start_time: datetime
    end_time: datetime
    status: str
    employee_id: str | None
    customer_id: str | None
    # Denormalized display fields — populated by the route handler
    customer_name: str | None = None
    employee_name: str | None = None
    service_name: str | None = None
    dry_run: bool = False

    @classmethod
    def from_domain(
        cls,
        appointment: Appointment,
        dry_run: bool = False,
        *,
        customer_name: str | None = None,
        employee_name: str | None = None,
        service_name: str | None = None,
    ) -> AppointmentOut:
        return cls(
            **appointment.model_dump(exclude={"customer_name", "employee_name", "service_name"}),
            dry_run=dry_run,
            customer_name=customer_name,
            employee_name=employee_name,
            service_name=service_name,
        )
```

Route handlers typically fetch the display-name enrichment data in parallel using `asyncio.gather`:

```python
customer, employee, service = await asyncio.gather(
    customer_svc.get(appt.customer_id) if appt.customer_id else asyncio.sleep(0),
    employee_svc.get(appt.employee_id) if appt.employee_id else asyncio.sleep(0),
    service_svc.get(appt.service_id) if appt.service_id else asyncio.sleep(0),
)
```

---

## Error responses

All domain errors are `HaloError` subclasses raised in service or DAO code. The global exception handler in `app.py` converts them to JSON:

```json
{"code": "CONFLICT", "message": "Appointment overlaps with an existing booking"}
```

| Exception class | HTTP status | `code` field |
|-----------------|------------|--------------|
| `NotFoundError` | 404 | `NOT_FOUND` |
| `ConflictError` | 409 | `CONFLICT` |
| `DuplicateError` | 409 | `CONFLICT` |
| `ForbiddenError` | 403 | `FORBIDDEN` |
| `BadRequestError` | 400 | `BAD_REQUEST` |
| `ServiceUnavailableError` | 503 | `SERVICE_UNAVAILABLE` |
| `HaloError` (base) | 500 | `INTERNAL_ERROR` |

Route handlers should annotate expected error responses in the decorator for OpenAPI documentation:

```python
@router.delete("/{appointment_id}",
    responses={404: {"model": ErrorDetail}, 409: {"model": ErrorDetail}})
async def cancel_appointment(...) -> AppointmentOut: ...
```

The `ErrorDetail` response model is defined in `src/halo/api/models/errors.py`.

---

## Authentication and authorization

Routes are protected by declaring a dependency on the appropriate `require_*` function from `api/deps.py`:

```python
# Require any authenticated staff member (ADMIN, OUTLET_ADMIN, or STAFF)
current_user: User = Depends(require_staff)

# Require admin role only
current_user: User = Depends(require_admin)

# Require admin or outlet-admin role
current_user: User = Depends(require_outlet_admin_or_admin)
```

The `get_current_user` dependency accepts a JWT Bearer token from either:
- The `Authorization: Bearer <token>` header, or
- The `?token=<token>` query parameter (used for WebSocket connections and SSE)

Dependencies can be applied at the router level (all routes in the module) or per-handler. Apply at the router level when all routes in the module share the same auth requirement.

### Role-based data scoping

The STAFF role has automatic data scoping applied inline in route handlers. When the current user is STAFF, their `employee_id` is used to filter queries:

```python
if current_user.role == UserRole.STAFF:
    effective_employee_id = current_user.employee_id
```

Do not implement this scoping in service or DAO code — keep it in the route handler so it remains visible and auditable at the boundary layer.

---

## Dry-run mode

All mutating endpoints (POST, PATCH, DELETE) should support an optional `dry_run: bool = Query(False)` parameter. When `dry_run=True`:
- All validation runs as normal
- The service layer receives `dry_run=True` and skips persistence
- The response returns a `200` status code (not `201` for creates) with `dry_run: True` in the body

This allows the frontend and tests to validate inputs without actually writing to the database.

---

## Pagination and filtering

There is no generic pagination framework. Pagination is implemented per-endpoint as needed, typically via `start_date`/`end_date` range parameters for time-series data or `limit`/`offset` for list endpoints. Check the existing routes in `api/routes/` for the current patterns before implementing a new list endpoint.

---

## WebSocket

The WebSocket handler is at `src/halo/api/ws/chat.py`, accessible at `/ws/chat`. It accepts the JWT via a `?token=` query parameter (WebSocket connections cannot send custom headers in browsers).

The protocol uses JSON messages with a `type` field: `delta` (streaming assistant text), `done` (turn complete), `error` (unrecoverable error, connection will close with code 4000), and `staff` (human agent message).

---

## OpenAPI documentation

The OpenAPI schema is auto-generated by FastAPI from route decorators and Pydantic models. It is accessible at `/docs` (Swagger UI) and `/redoc` when the server is running.

For CI and the frontend client generation workflow, the schema is dumped to `frontend/openapi.json` by `make generate-openapi` — this runs the FastAPI app's `app.openapi()` method directly without starting a server. The CI pipeline verifies the committed `openapi.json` matches the generated output.

After any API change, run `make orval` to regenerate the TypeScript client.
