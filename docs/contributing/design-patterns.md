# Design Patterns & Techniques

Recurring architectural patterns in the codebase: when to use them, where they appear, and how to implement them correctly.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## DAO pattern

**What it solves:** Separates database query logic from business logic. DAOs are the only place where SQLAlchemy ORM queries appear.

**How it works:** Each bounded context has a `dao.py` with a `@dataclass` class that accepts an `AsyncSession`. The DAO has no knowledge of how the session was created or when it will be committed — that is always the caller's responsibility.

```python
# src/halo/domain/appointments/dao.py
@dataclass
class AppointmentDAO:
    session: AsyncSession

    async def create(self, appointment: Appointment) -> Appointment:
        row = appointment.to_orm()
        self.session.add(row)
        await self.session.flush()  # assigns DB-generated fields without committing
        await self.session.refresh(row)
        return _from_row(row)

    async def get_by_id(self, appointment_id: str) -> Appointment | None:
        row = await self.session.get(AppointmentORM, appointment_id)
        return _from_row(row) if row else None

    async def cancel(self, appointment_id: str) -> Appointment:
        row = await self.session.get(AppointmentORM, appointment_id)
        if row is None:
            raise NotFoundError(f"Appointment {appointment_id} not found")
        row.status = AppointmentStatus.CANCELLED
        await self.session.flush()
        return _from_row(row)
```

**The `_from_row()` function** is a module-level private function in each `dao.py` that converts an ORM row to a domain model. It is never called from outside the DAO module.

```python
def _from_row(row: AppointmentORM) -> Appointment:
    return Appointment(
        id=row.id,
        title=row.title,
        start_time=row.start_time,
        ...
    )
```

**Rule:** DAOs never call `session.commit()`. They may call `session.flush()` to materialize changes within the transaction. Commits happen at the service or route handler level.

---

## Service pattern

**What it solves:** Orchestrates multiple DAO calls and cross-context logic. Services are the public API of a bounded context — route handlers and agent tools call services, never DAOs directly.

**How it works:** Each bounded context has a `service.py` with a `@dataclass` class that accepts an `AsyncSession`. Sub-services are composed via `__post_init__` using `field(init=False)`, keeping the constructor clean.

```python
# src/halo/domain/appointments/service.py
@dataclass
class AppointmentService:
    session: AsyncSession
    db: Database | None = field(default=None, kw_only=True)  # optional, for notifications

    _dao: AppointmentDAO = field(init=False)
    _employee_svc: EmployeeService = field(init=False)
    _avail_svc: AvailabilityService = field(init=False)

    def __post_init__(self) -> None:
        self._dao = AppointmentDAO(self.session)
        self._employee_svc = EmployeeService(self.session)
        self._avail_svc = AvailabilityService(self.session)

    async def create(
        self, title: str, start_time: datetime, end_time: datetime,
        employee_id: str | None = None, dry_run: bool = False, ...
    ) -> Appointment:
        # Validation (always runs, even in dry_run)
        if employee_id:
            await self._avail_svc.check_conflict(employee_id, start_time, end_time)
        appointment = Appointment.new(title=title, start_time=start_time, ...)
        if dry_run:
            return appointment  # skip persistence
        return await self._dao.create(appointment)
```

**Rule:** Services own the `dry_run` check. They validate inputs regardless of `dry_run`, then skip the DAO call when `dry_run=True`.

---

## Domain model pattern

**What it solves:** Keeps domain objects decoupled from SQLAlchemy ORM types. Domain models are plain Pydantic `BaseModel` instances that can be created, passed around, and serialized without any DB awareness.

**How it works:** Each bounded context has a `models.py` with one or more Pydantic `BaseModel` classes. Domain objects are created via a `@classmethod new()` factory that generates a UUID and populates all required fields:

```python
# src/halo/domain/appointments/models.py
class Appointment(BaseModel):
    id: str
    title: str
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus = AppointmentStatus.CONFIRMED
    employee_id: str | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def new(
        cls, title: str, start_time: datetime, end_time: datetime,
        employee_id: str | None = None, ...
    ) -> Appointment:
        now = datetime.now(UTC)
        return cls(
            id=str(uuid4()),
            title=title,
            start_time=start_time,
            end_time=end_time,
            created_at=now,
            updated_at=now,
        )

    def to_orm(self) -> AppointmentORM:
        return AppointmentORM(**self.model_dump())
```

The `to_orm()` method exists on domain models to create ORM rows for persistence. The reverse direction (ORM → domain) always goes through `_from_row()` in the DAO, never through a method on the domain model itself.

---

## API response model pattern

**What it solves:** Decouples the internal domain model from the shape returned by the API. Response models can include denormalized display fields (like `customer_name`) that are fetched by the route handler and injected via `from_domain()`.

```python
# src/halo/api/models/appointments.py
class AppointmentOut(BaseModel):
    id: str
    title: str
    status: str
    customer_name: str | None = None   # denormalized — not in domain model
    employee_name: str | None = None
    dry_run: bool = False

    @classmethod
    def from_domain(
        cls, appointment: Appointment,
        dry_run: bool = False,
        *,
        customer_name: str | None = None,
        employee_name: str | None = None,
    ) -> AppointmentOut:
        return cls(
            **appointment.model_dump(exclude={"customer_name", "employee_name"}),
            dry_run=dry_run,
            customer_name=customer_name,
            employee_name=employee_name,
        )
```

Route handlers fetch the enrichment data in parallel when building list responses:

```python
enriched = await asyncio.gather(*[
    _enrich_appointment(appt, customer_svc, employee_svc, service_svc)
    for appt in appointments
])
```

---

## Error hierarchy pattern

**What it solves:** Provides a consistent error model across the entire application, from DB queries through HTTP responses.

**How it works:** Domain errors are raised as `HaloError` subclasses at the DAO or service boundary. The global exception handler in `app.py` catches any `HaloError` and converts it to the appropriate HTTP response. Agent tools catch `HaloError` subclasses and convert them to user-readable strings for the LLM.

```python
# Raised in DAO or service:
if existing.status == AppointmentStatus.CANCELLED:
    raise ConflictError(f"Appointment {appointment_id} is already cancelled")

# Caught at route boundary (implicitly — global handler does this):
# → 409 {"code": "CONFLICT", "message": "Appointment abc123 is already cancelled"}

# Caught in agent tool (explicitly):
async def cancel_appointment(ctx: RunContext[BookingDeps], appointment_id: str) -> str:
    try:
        result = await ctx.deps.booking.cancel(appointment_id, dry_run=ctx.deps.dry_run)
        return f"Appointment {appointment_id} has been cancelled."
    except NotFoundError:
        return f"No appointment found with ID {appointment_id}."
    except ConflictError as e:
        return f"Cannot cancel: {e.message}"
```

**Rule:** Never raise `HaloError` subclasses in route handlers or agent tools — those are the catch boundaries. Raise in DAO and service code; catch at the edge.

---

## Dry-run pattern

**What it solves:** Allows full validation of a booking operation without writing to the database. Used by the `--dry-run` CLI flag and the `?dry_run=true` query parameter on mutating API endpoints.

**How it works:** The `dry_run: bool = False` parameter is threaded through the call chain from route → service → DAO. Validation always runs. When `dry_run=True`, the service returns the would-be result without calling `dao.create()`.

```python
# In service:
async def create(self, ..., dry_run: bool = False) -> Appointment:
    # Validation always runs:
    await self._avail_svc.check_conflict(employee_id, start_time, end_time)
    appointment = Appointment.new(...)
    if dry_run:
        return appointment  # return the unsaved object
    return await self._dao.create(appointment)  # persist only when not dry_run
```

The response model includes `dry_run: bool = False` so callers can distinguish a real booking from a dry-run validation response.

---

## Dependency injection (FastAPI)

**How it works:** `api/deps.py` holds a module-level `_db: Database | None` global. All `Depends()` injectors read from this global:

```python
# deps.py
_db: Database | None = None

def _get_db_instance() -> Database:
    if _db is None:
        _db = Database(settings.postgres.dsn)
        _db.connect()
    return _db

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    db = _get_db_instance()
    session = db.session()
    try:
        yield session
    finally:
        await session.close()

async def get_booking_service(session: AsyncSession = Depends(get_db)) -> AppointmentService:
    return AppointmentService(session=session, db=_get_db_instance())
```

**Testing override:** Integration tests override `_db` by mutating the module-level global before `create_app()` is called:

```python
import halo.api.deps as deps
deps._db = test_db   # inject test DB
app = create_app()
# ... tests run ...
deps._db = None      # reset after
```

This is the canonical DI pattern for testing. Do not introduce a proper DI container — the module-level global approach is intentional.

---

## SmartBooking orchestration

**What it solves:** `SmartBookingService` in `domain/smart_booking/service.py` handles the "book any available employee" flow, which requires coordinating across `AvailabilityService`, `CustomerService`, `EmployeeService`, and `AppointmentService`.

```python
async def book_any(
    self, service_id: str, customer_email: str, start_time: str, ...
) -> Appointment:
    # 1. Find all employees assigned to this service
    employees = await self._employee_svc.list_by_service(service_id)
    # 2. Try each employee until one succeeds
    for employee in employees:
        try:
            return await self.book(service_id, employee.id, customer_email, start_time, ...)
        except ConflictError:
            continue  # try next employee
    raise ConflictError("No available employees for this service at the requested time")
```

This is the pattern the `smart_book_any` agent tool uses. The `smart_book` tool calls `book()` directly when the customer has already chosen an employee.
