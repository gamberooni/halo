# Testing Strategy

Test layout, runners, fixtures, DB isolation, and the critical rules that prevent deadlocks and data contamination.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Overview

The test suite is split into two tiers:

| Tier | Location | DB? | Speed | Purpose |
|------|----------|-----|-------|---------|
| Unit | `tests/unit/` | No | Milliseconds | Pure logic, mocked dependencies |
| Integration | `tests/integration/` | Yes (port 5433) | Seconds | Real DB, real HTTP, real service composition |

There are no pytest markers registered — the tiers are selected by directory path (`make test-unit` runs `pytest tests/unit/`, etc.).

---

## Quick start

```bash
# Start the test database (separate from dev DB — see Critical Rules below)
make test-db-up

# Apply migrations to the test DB
make test-db-migrate

# Run all tests
make test

# Tear down the test DB (optional — can leave it running between sessions)
make test-db-down
```

One-shot from scratch (useful for CI-equivalent verification):

```bash
make test-fresh
```

---

## Test database

The test database is completely separate from the development database:

| | Dev DB | Test DB |
|--|--------|---------|
| Port | 5432 | 5433 |
| Docker Compose file | `docker-compose.yml` | `docker-compose.test.yml` |
| Volume type | Named volume (persistent) | tmpfs (no persistence, fast) |
| DSN env var | `HALO__POSTGRES__*` settings | `TEST_PG_DSN` |

The `pytest_configure` hook in `tests/conftest.py` sets `TEST_PG_DSN` to the port 5433 default if not already set, so `uv run pytest` always targets the test DB without any manual env var setup.

`make test-db-migrate` runs Alembic with `TEST_ALEMBIC_URL` set to the test DB DSN. The Alembic `env.py` checks for this variable and overrides `sqlalchemy.url` when it is present.

---

## Fixtures

All root fixtures are in `tests/conftest.py`. All integration HTTP fixtures are in `tests/integration/conftest.py`.

### Root fixtures

```python
@pytest_asyncio.fixture
async def db():
    """NullPool Database connected to the test DB. Truncates ALL tables before each test."""
    database = Database(TEST_DSN)
    database.connect(use_null_pool=True)  # NullPool + idle_in_transaction_session_timeout=30000ms
    async with database.session() as session:
        await session.execute(text(f"TRUNCATE {ALL_TABLES} RESTART IDENTITY CASCADE"))
        await session.commit()
    yield database
    await database.close()

@pytest_asyncio.fixture
async def session(db):
    """Single AsyncSession from the test DB."""
    async with db.session() as s:
        yield s
```

DAO and service fixtures follow the same pattern:

```python
@pytest_asyncio.fixture
async def appt_dao(session): return AppointmentDAO(session)

@pytest_asyncio.fixture
async def booking_svc(session, db):
    return AppointmentService(session=session, db=db)
```

### Integration fixtures

```python
@pytest_asyncio.fixture
async def client():
    """ASGI test client with a fresh test DB. Uses DI override to inject the test Database."""
    db = await _setup_db()
    import halo.api.deps as deps
    deps._db = db         # DI override — inject test DB before create_app()
    limiter._storage.reset()  # reset rate limiter between tests
    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
        yield c
    deps._db = None
    await db.close()

@pytest_asyncio.fixture
async def auth_client():
    """Same as client, but pre-authenticated as admin@example.com / secret123 (role: ADMIN)."""
```

The `auth_client` fixture creates a fresh `admin@example.com` user, logs in, and attaches the Bearer JWT to all requests. Use it for any test that requires authentication.

---

## Writing tests

### `asyncio_mode = "auto"`

The `pyproject.toml` sets `asyncio_mode = "auto"`, so all `async def test_*` functions run automatically in an asyncio event loop. You do not need `@pytest.mark.asyncio`.

A fresh event loop is created per test (`asyncio_default_fixture_loop_scope = "function"`).

### Unit test pattern

```python
# tests/unit/test_booking_tools.py
from unittest.mock import AsyncMock
from halo.agent.tools import booking

def _make_ctx(dry_run: bool = False):
    """Build a minimal RunContext with mocked deps."""
    deps = BookingDeps(
        booking=AsyncMock(),
        availability=AsyncMock(),
        smart_booking=AsyncMock(),
        session=AsyncMock(),
        dry_run=dry_run,
    )
    return MockRunContext(deps=deps)

class TestSmartBook:
    async def test_success_returns_confirmation_message(self):
        ctx = _make_ctx()
        ctx.deps.smart_booking.book = AsyncMock(return_value=_make_appointment())
        result = await booking.smart_book(ctx, service_id="svc1", ...)
        assert "confirmed" in result.lower()

    async def test_conflict_returns_friendly_message(self):
        ctx = _make_ctx()
        ctx.deps.smart_booking.book = AsyncMock(side_effect=ConflictError("slot taken"))
        result = await booking.smart_book(ctx, service_id="svc1", ...)
        assert "Cannot book" in result
```

### Integration test pattern (DAO)

```python
# tests/integration/test_appointment_dao.py
class TestConflictDetection:
    async def test_overlapping_appointments_detected(self, session, appt_dao, employee_dao):
        employee = await employee_dao.create(Employee.new(name="Alice", email="alice@test.com"))
        appt1 = await appt_dao.create(Appointment.new(
            title="First", employee_id=employee.id,
            start_time=dt(10, 0), end_time=dt(11, 0)
        ))
        overlapping = await appt_dao.list_confirmed_in_range(
            start=dt(10, 30), end=dt(11, 30), employee_id=employee.id
        )
        assert len(overlapping) == 1
        assert overlapping[0].id == appt1.id
```

### Integration test pattern (HTTP)

```python
# tests/integration/test_appointments_api.py
class TestCreateAppointment:
    async def test_create_returns_201(self, auth_client):
        resp = await auth_client.post("/appointments", json={
            "title": "Facial",
            "start_time": "2026-06-01T10:00:00",
            "end_time": "2026-06-01T11:00:00",
        })
        assert resp.status_code == 201
        assert resp.json()["status"] == "confirmed"

    async def test_overlap_returns_409(self, auth_client):
        body = {"title": "Facial", "start_time": "...", "end_time": "..."}
        await auth_client.post("/appointments", json=body)
        resp = await auth_client.post("/appointments", json=body)  # identical
        assert resp.status_code == 409
        assert resp.json()["code"] == "CONFLICT"
```

---

## Critical rules — read before touching tests

These rules exist because PostgreSQL's table-level exclusive locks during `TRUNCATE` can cause indefinite deadlocks when different tests truncate different subsets of tables.

### RULE 1: Never hardcode a DSN pointing to port 5432

All test files must use:

```python
TEST_DSN = os.getenv("TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test")
```

Using port 5432 in tests risks wiping out your development data.

### RULE 2: Never write a TRUNCATE with a different table list

Every `TRUNCATE` in the test suite must use the exact same set of tables in the exact same order. This canonical set is defined in `tests/_tables.py` as the `ALL_TABLES` constant and is imported by both `tests/conftest.py` and `tests/integration/conftest.py`.

PostgreSQL acquires table-level exclusive locks in the listed order. If two concurrent tests truncate tables in different orders, they will deadlock (symptom: tests hang indefinitely after collection with zero output, no error messages).

### RULE 3: Never leave a session open across test boundaries

Always use `async with db.session() as session:` — the context manager ensures the session is closed when the block exits. An `idle in transaction` connection holds locks that block every subsequent `TRUNCATE` statement in other tests.

### RULE 4: Update ALL_TABLES when adding a migration

When you add a new table via Alembic, add it to the `ALL_TABLES` constant in `tests/_tables.py`. This file is the single source of truth — both conftest files import from it. Keeping them in sync ensures the TRUNCATE lock order remains consistent.

### RULE 5: Run `make test-db-migrate` after any new migration

The test database (port 5433) is not automatically migrated when you run `alembic upgrade head`. You must explicitly run:

```bash
make test-db-migrate
```

If you forget, integration tests will fail with `UndefinedTable` errors or SQLAlchemy column mapping errors.

---

## Canonical ALL_TABLES

The current canonical table list (28 tables in deadlock-safe TRUNCATE order):

```
appointments, availability_rule_services, availability_rules,
availability_overrides, employee_schedules, employee_schedule_services,
merge_suggestions, customer_links, customer_ai_insights, customer_notes,
employee_services, employees, customers, services, conversations, messages,
token_blacklist, users, meta_template_configs, reply_snippets,
blasts, blast_recipients, blast_opt_outs,
outlets, employee_outlets, outlet_services, business_closures, employee_leaves
```

---

## Frontend tests

Frontend tests use [Vitest](https://vitest.dev/) + [Testing Library](https://testing-library.com/) for React components.

```bash
make frontend-test   # single-run (CI mode)
npm run test:watch   # watch mode (development)
```

Tests are co-located next to source files: `ComponentName.test.tsx` lives in the same directory as `ComponentName.tsx`. There is also `src/pages/admin/__tests__/pageSmoke.test.tsx` for lightweight cross-page smoke tests.

### Mocking the API

Use `vi.hoisted()` to mock the axios instance before module resolution:

```typescript
const mockApi = vi.hoisted(() => ({
    get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn(),
}));
vi.mock("@/api/axios-instance", () => ({ default: mockApi }));
```

### Mocking FullCalendar

FullCalendar is always mocked in tests because it uses canvas rendering that doesn't work in jsdom:

```typescript
vi.mock("@fullcalendar/react", () => ({
    default: vi.fn(() => <div data-testid="fullcalendar" />),
}));
```

### Auth in frontend tests

The auth token for the axios interceptor is stored in a module-level variable (`_authToken` in `auth.tsx`). To set it in tests without going through the React context:

```typescript
import { _setAuthTokenForTesting } from "@/lib/auth";
beforeEach(() => { _setAuthTokenForTesting("test-token"); });
afterEach(() => { _setAuthTokenForTesting(null); });
```
