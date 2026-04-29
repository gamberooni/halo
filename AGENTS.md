# AGENTS.md — booking-agent

Developer and agent reference for this repository. No `.cursorrules`, `.github/copilot-instructions.md`, or existing `AGENTS.md` were found. Project-specific guidelines live in `.opencode/guidelines/` and are loaded automatically by opencode.

---

## Project Overview

Python 3.12 CLI + AI agent (pydantic-ai) for booking appointments. Uses SQLAlchemy 2.x async ORM + asyncpg + PostgreSQL. Managed entirely with `uv`.

**Stack:** Python 3.12 · pydantic-ai · SQLAlchemy async · asyncpg · PostgreSQL 17 · Alembic · Click · pydantic-settings · hatchling

---

## Environment Setup

```bash
uv sync --group dev          # install all deps including dev group into .venv
docker compose up -d         # start PostgreSQL 17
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
uv run alembic upgrade head       # apply migrations
uv run alembic revision --autogenerate -m "description"  # generate migration
uv lock --check                   # verify lockfile is current (use in CI)
uv sync --group dev               # install/sync all dependencies
```

---

## Testing

Tests require a running PostgreSQL instance (`docker compose up -d`).

```bash
# Run all tests
uv run pytest

# Run a single test file
uv run pytest tests/test_calendar.py

# Run a single test class
uv run pytest tests/test_calendar.py::TestConflictDetection

# Run a single test function
uv run pytest tests/test_calendar.py::TestConflictDetection::test_overlapping_appointments

# Run by marker
uv run pytest -m unit
uv run pytest -m integration
uv run pytest -m "not slow and not external"

# Run with coverage
uv run pytest --cov=src/ --cov-report=term-missing

# Run quietly (default addopts include -q --tb=short)
uv run pytest -v    # verbose override
```

**Configuration** (`pyproject.toml`):
- `asyncio_mode = "auto"` — no `@pytest.mark.asyncio` decorator needed on async tests
- `asyncio_default_fixture_loop_scope = "session"`
- All current tests are integration tests hitting a real DB; tables are truncated between tests

**Target structure** (migrate toward this):
```
tests/
├── unit/          # no I/O, milliseconds
├── integration/   # real DB, real components
└── e2e/           # full system via CLI
```

---

## Linting, Formatting & Type Checking

These tools are **intended** per `.opencode/guidelines/code-quality-tooling.md` but not yet wired into `pyproject.toml`. Add config before running.

```bash
uv run ruff check src/ tests/              # lint
uv run ruff check --fix src/ tests/        # lint + auto-fix (never in CI)
uv run ruff format src/ tests/             # format
uv run ruff format --check src/ tests/     # format check (CI only)
uv run ty check                            # type check
uv run pre-commit run --all-files          # run all hooks manually
```

**`pyproject.toml` quality config to add:**
```toml
[dependency-groups]
dev = ["pytest>=8.0.0", "pre-commit>=3.7.0"]

[tool.ruff]
target-version = "py312"
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"

[tool.ty.src]
include = ["src", "tests"]

[tool.ty.terminal]
error-on-warning = true
```

**CI pipeline order:**
1. `uv lock --check` — detect lockfile drift
2. `uv sync --group dev`
3. `uv run ruff check src/ tests/`
4. `uv run ruff format --check src/ tests/`
5. `uv run ty check`
6. `uv run pytest`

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
├── src/booking_agent/    # installable package (src/ layout)
│   ├── agent.py          # pydantic-ai Agent + tool functions
│   ├── deps.py           # BookingDeps dataclass (DI container)
│   ├── models.py         # domain dataclasses + enums
│   ├── settings.py       # pydantic-settings config
│   ├── calendar/         # business logic (create/cancel/list/availability)
│   ├── storage/          # SQLAlchemy ORM, repositories, Database wrapper
│   └── cli/              # Click entrypoint + seed command
├── tests/                # pytest tests (outside src/)
├── alembic/              # async Alembic migrations
├── .opencode/guidelines/ # 8 detailed project guidelines (loaded by opencode)
├── docker-compose.yml    # PostgreSQL 17
├── pyproject.toml        # single source of truth for all config
└── uv.lock               # committed lockfile — never edit manually
```

`uv.lock` is always committed. `.venv/` is never committed. All tool config lives in `pyproject.toml` — no separate `.flake8`, `mypy.ini`, or config files.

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
