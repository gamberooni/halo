# AGENTS.md — booking-agent

Developer and agent reference for this repository. Project-specific guidelines live in `.opencode/guidelines/` and are loaded automatically by opencode.

---

## Project Overview

Python 3.12 CLI + AI agent (pydantic-ai) for booking appointments. Uses SQLAlchemy 2.x async ORM + asyncpg + PostgreSQL. Managed entirely with `uv`.

**Stack:** Python 3.12 · pydantic-ai · SQLAlchemy async · asyncpg · PostgreSQL 17 · Alembic · Click · pydantic-settings · hatchling · React + Vite (frontend)

---

## Environment Setup

```bash
uv sync --group dev          # install all deps including dev group into .venv
docker compose up -d         # start PostgreSQL 17 (dev, port 5432)
uv run alembic upgrade head  # apply all DB migrations
cp .env.example .env         # fill in Azure OpenAI + Postgres credentials
uv run booking-agent seed    # seed default Mon–Fri 09:00–18:00 availability rules
```

Key environment variables (use `__` as nested delimiter, prefix `BOOKING_AGENT__`):

```
BOOKING_AGENT__AZURE_OPENAI__ENDPOINT
BOOKING_AGENT__AZURE_OPENAI__API_KEY
BOOKING_AGENT__AZURE_OPENAI__MODEL
BOOKING_AGENT__POSTGRES__HOST / PORT / USER / PASSWORD / DATABASE
BOOKING_AGENT__TIMEZONE
```

---

## Build & Run Commands

```bash
uv run booking-agent              # interactive REPL
uv run booking-agent -m "..."     # single message mode
uv run booking-agent --dry-run    # dry-run (no writes)
uv run alembic upgrade head       # apply migrations (dev DB)
uv run alembic revision --autogenerate -m "description"  # generate migration
uv lock --check                   # verify lockfile is current (use in CI)
uv sync --group dev               # install/sync all dependencies
```

---

## Testing

Tests run against an **isolated test database** on port **5433** — completely separate from the dev instance on 5432. Never run tests directly against the dev DB.

### Quick start

```bash
make test-db-up       # start test Postgres container (port 5433, in-memory tmpfs)
make test-db-migrate  # apply all Alembic migrations to the test DB
make test             # run the full suite against the test DB
make test-db-down     # tear down the test container (optional, stops it)
```

One-shot from scratch (tears down at the end):

```bash
make test-fresh       # test-db-reset + test + test-db-down
```

### Test DB environment

| Variable | Value |
|---|---|
| `TEST_PG_DSN` | `postgresql+asyncpg://booking:booking@localhost:5433/booking_test` |
| `TEST_ALEMBIC_URL` | same but asyncpg — set automatically by `make test-db-migrate` |

`TEST_PG_DSN` is injected by `make test` via `Makefile`. It is also set by the `pytest_configure` hook in `tests/conftest.py` as a default, so running `uv run pytest` directly will target port 5433 too.

### Running specific tests

```bash
make test                                         # full suite
make test-unit                                    # tests/unit/ only (no DB needed)
make test-integration                             # tests/integration/ only
make test-cov                                     # with coverage report

# Or invoke pytest directly (TEST_PG_DSN is set by conftest.py hook):
uv run pytest tests/test_chat_dao.py
uv run pytest tests/test_chat_dao.py::TestConflictDetection
uv run pytest tests/integration/ -v
```

### Test configuration (`pyproject.toml`)

- `asyncio_mode = "auto"` — no `@pytest.mark.asyncio` decorator needed
- `asyncio_default_fixture_loop_scope = "function"`
- All integration tests hit a real DB; each test truncates all tables via fixture

### Test structure

```
tests/
├── unit/          # no I/O, milliseconds — mock everything
├── integration/   # real DB, real components — use conftest fixtures
│   ├── conftest.py            # shared fixtures: client, auth_client, ALL_TABLES
│   └── test_*.py
├── conftest.py    # root fixtures: db, session, DAO/service fixtures; pytest_configure hook
└── e2e/           # (future) full system via CLI
```

---

## Critical Testing Rules — Read Before Touching Tests

### ❌ NEVER: hardcode a DSN pointing to port 5432

All test files must use:
```python
TEST_DSN = os.getenv("TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test")
```
Never `"...localhost:5432/booking"`. Running tests against the dev DB contaminates it and can cause lock conflicts with the running server.

### ❌ NEVER: write a `TRUNCATE` with a different table list

Every `TRUNCATE` in every test file must truncate **exactly the same set of tables**. The canonical set is defined in `tests/integration/conftest.py` as `ALL_TABLES` and mirrored in `tests/conftest.py` as `_ALL_TABLES`.

**Why this matters:** PostgreSQL acquires table-level exclusive locks for `TRUNCATE`. If two concurrent test fixtures run `TRUNCATE` with overlapping-but-different table sets (e.g. one includes `prompt_templates`, another doesn't), they deadlock waiting for each other's locks. The symptom is tests hanging indefinitely after collection with no output.

**What causes the deadlock:**
1. Fixture A acquires lock on `conversations` then waits for `prompt_templates`
2. Fixture B acquired lock on `prompt_templates` and now waits for `conversations`
3. Both hang forever

**The fix:** always use the canonical `ALL_TABLES` string. When you add a new table to the schema, add it to `ALL_TABLES` in **both** `tests/conftest.py` (`_ALL_TABLES`) and `tests/integration/conftest.py` (`ALL_TABLES`) at the same time as you add the migration.

### ❌ NEVER: leave a session open across test boundaries

Always close sessions in a `finally` block or use `async with db.session() as session:`. An `idle in transaction` connection holds locks that block every subsequent `TRUNCATE`, causing the same deadlock/hang symptom described above.

### ✅ DO: add new tables to ALL_TABLES when adding migrations

When you create a new Alembic migration that adds a table, immediately update both `_ALL_TABLES` / `ALL_TABLES` constants in the two conftest files. This is a required step alongside the migration — do it in the same commit.

### ✅ DO: run `make test-db-migrate` after any new migration

The test DB is separate from the dev DB. Alembic only auto-applies migrations to the dev DB (`alembic upgrade head`). After adding a migration, run `make test-db-migrate` to apply it to the test DB as well.

---

## Linting, Formatting & Type Checking

```bash
uv run ruff check src/ tests/              # lint
uv run ruff check --fix src/ tests/        # lint + auto-fix (never in CI)
uv run ruff format src/ tests/             # format
uv run ruff format --check src/ tests/     # format check (CI only)
uv run ty check                            # type check
uv run pre-commit run --all-files          # run all hooks manually
```

**CI pipeline order:**
1. `uv lock --check` — detect lockfile drift
2. `uv sync --group dev`
3. `uv run ruff check src/ tests/`
4. `uv run ruff format --check src/ tests/`
5. `uv run ty check`
6. `make test` (uses isolated test DB)

---

## Code Style Guidelines

### Imports

Every `.py` file must begin with `from __future__ import annotations`. Always use absolute imports — never relative (no `from .models import ...`). Group: stdlib → third-party → internal, separated by blank lines.

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from pydantic_ai import Agent
from sqlalchemy import select

from booking_agent.deps import BookingDeps
from booking_agent.storage import Database
```

### Naming Conventions

| Category | Convention | Example |
|---|---|---|
| Classes | `PascalCase` | `AppointmentRepository` |
| Functions / methods | `snake_case` | `create_appointment` |
| Private helpers (module-level) | `_snake_case` | `_to_row`, `_from_row` |
| Private instance attributes | `self._name` | `self._db`, `self._engine` |
| Constants / module-level data | `UPPER_SNAKE` | `SYSTEM_INSTRUCTIONS` |
| ORM row classes | `<Name>Row` suffix | `Appointment` |
| Enum values | `UPPER_SNAKE` | `CONFIRMED`, `CANCELLED` |
| Test functions | `test_<what>_<condition>_<outcome>` | `test_create_overlapping_raises_conflict` |
| Test classes | `Test<Subject>` | `TestConflictDetection` |

### Type Annotations

- Annotate **all** function parameters and return types, including `-> None`
- Prefer `str | None` over `Optional[str]`; `from __future__ import annotations` enables forward refs
- Use `@dataclass` for domain/business objects; `BaseModel` for validation, DTOs, and config
- Use `str(Enum)` pattern: `class AppointmentStatus(str, Enum)`
- Use SQLAlchemy 2.x typed ORM: `Mapped[str]`, `mapped_column()`
- Generic containers: `list[Appointment]`, `dict[str, int]` (lowercase, not `List`/`Dict`)
- Use `typing.Protocol` for structural interfaces (preferred over ABC when duck-typing is sufficient)

### Error Handling

Three distinct patterns — pick the right one:

1. **Union return for expected domain failures** (caller checks `isinstance`):
   ```python
   async def create_appointment(...) -> Appointment | ConflictError:
       if conflicting:
           return ConflictError(...)
       return await repo.create(appointment)
   ```

2. **`raise ValueError` for precondition violations:**
   ```python
   if appointment is None:
       raise ValueError(f"Appointment {appointment_id} not found")
   ```

3. **Catch at agent tool boundary, return `str` to the LLM:**
   ```python
   try:
       result = await calendar_cancel(...)
   except ValueError as e:
       return str(e)
   ```

4. **`assert` for programmer errors only** (never user input):
   ```python
   assert self._engine is not None, "Database.connect() must be called first."
   ```

Never let third-party exceptions propagate to callers — catch and re-raise as domain exceptions.

### Async Patterns

The entire data layer is async. Use `async with` context managers for sessions — never manually close.

```python
async with self._db.session() as session:
    result = await session.execute(select(...).where(...))
    rows = result.scalars().all()
```

Use `asyncio.run()` at CLI entrypoints to bridge sync Click with async code. Avoid `asyncio.gather` unless concurrency is explicitly required.

### Class & Module Structure

- **Repositories** accept `Database` (not a session); they manage session lifecycle internally
- Data mapping helpers (`_to_row`, `_from_row`) are **module-level private functions**, not methods
- Use `@staticmethod` factory methods on domain objects: `Appointment.new(...)`
- Use `@dataclass` for service/manager classes
- Use composition over inheritance for injecting behaviour
- Prefix internal modules with `_` (e.g., `_rules.py`) to signal they are not public API

### Configuration

Use `pydantic-settings.BaseSettings` with nested `pydantic.BaseModel` sections. Use `env_nested_delimiter = "__"` to map `BOOKING_AGENT__POSTGRES__HOST` to `settings.postgres.host`. Never read `os.environ` directly at call sites — always import `settings`.

### Dry-Run Pattern

Thread `dry_run: bool = False` through call chains. Validation always runs; persistence is skipped when `dry_run=True` and the pre-persist object is returned.

---

## Project Layout

```
booking-agent/
├── src/booking_agent/         # installable package (src/ layout)
│   ├── agent/                 # pydantic-ai Agent, factory, prompts, tools
│   ├── api/                   # FastAPI app, routes, WebSocket, deps
│   ├── cli/                   # Click entrypoints (serve, seed, db-init)
│   ├── domain/                # bounded contexts: appointments, chat, customers,
│   │   │                      #   employees, services, availability, auth, templates
│   ├── infrastructure/        # ORM models, Database wrapper, mixins
│   ├── integrations/meta/     # Meta Graph API client, templates, scheduler
│   └── settings.py            # pydantic-settings config
├── frontend/                  # React + Vite admin SPA
│   └── src/pages/admin/       # page components (appointments, chat, templates, …)
├── tests/                     # pytest tests (outside src/)
│   ├── conftest.py            # root fixtures + pytest_configure DSN hook
│   ├── unit/                  # no I/O tests
│   ├── integration/           # DB integration tests
│   │   └── conftest.py        # ALL_TABLES constant + shared API fixtures
│   └── e2e/                   # (future)
├── alembic/                   # async Alembic migrations
│   └── env.py                 # reads TEST_ALEMBIC_URL env var to redirect migrations
├── docker-compose.yml         # dev PostgreSQL 17 (port 5432)
├── docker-compose.test.yml    # test PostgreSQL 17 (port 5433, tmpfs — no persistence)
├── Makefile                   # all canonical commands
├── pyproject.toml             # single source of truth for all config
└── uv.lock                    # committed lockfile — never edit manually
```

`uv.lock` is always committed. `.venv/` is never committed. All tool config lives in `pyproject.toml`.

---

## Key Guidelines (from `.opencode/guidelines/`)

- **`python-project-layout-and-packaging.md`** — src/ layout, uv workflow, lockfile, entry points
- **`code-quality-tooling.md`** — ruff + ty + pre-commit setup and CI pipeline
- **`testing-strategy.md`** — pyramid structure, markers, fixture design, DB isolation
- **`class-and-modeling-guidelines.md`** — dataclass vs BaseModel, composition, DI
- **`python-library-design-patterns.md`** — Facade, Strategy, Adapter, DIP/DI, SOLID
- **`use-pydantic-settings-for-configs.md`** — nested BaseSettings, env_nested_delimiter
- **`makefile-for-common-operations.md`** — canonical Makefile targets for all operations
- **`fastapi-routes-service-dao-pattern.md`** — routes → service → DAO layering (for future HTTP layer)
