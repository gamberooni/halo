# Halo — Backend

Python 3.12 · FastAPI · pydantic-ai · SQLAlchemy async · PostgreSQL 17 · uv

This is the backend package for the Halo appointment platform. For the full project overview and root-level commands see the [root README](../README.md).

---

## Setup

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker

```bash
# Install all dependencies (including dev group)
uv sync --directory backend --group dev

# Start dev PostgreSQL (port 5432)
docker compose up -d

# Apply migrations
uv run --directory backend alembic upgrade head

# Copy and fill in environment config
cp backend/.env.example backend/.env

# Seed Glow Spa demo data (idempotent)
uv run --directory backend halo seed

# Create an admin account
uv run --directory backend halo create-admin-user
```

Or from the repo root: `make install && make up && make db-upgrade && make seed`

---

## Environment Variables

All variables use the `HALO__` prefix with `__` as the nested delimiter.

```bash
HALO__LLM_PROVIDER=azure_openai          # or "deepseek"

# Azure OpenAI
HALO__AZURE_OPENAI__ENDPOINT=
HALO__AZURE_OPENAI__API_KEY=
HALO__AZURE_OPENAI__API_VERSION=2025-04-01-preview
HALO__AZURE_OPENAI__MODEL=

# DeepSeek
HALO__DEEPSEEK__API_KEY=
HALO__DEEPSEEK__BASE_URL=https://api.deepseek.com
HALO__DEEPSEEK__MODEL=deepseek-chat

# Database (defaults match docker compose up)
HALO__POSTGRES__HOST=localhost
HALO__POSTGRES__PORT=5432
HALO__POSTGRES__USER=booking
HALO__POSTGRES__PASSWORD=booking
HALO__POSTGRES__DATABASE=booking

HALO__TIMEZONE=Asia/Kuala_Lumpur
HALO__APP_ENV=dev                         # "dev" | "prod"
HALO__AUTH__SECRET_KEY=                   # required in prod; any string works in dev
```

`settings.py` loads `.env` relative to CWD — always run commands with `--directory backend` or from `backend/`.

---

## Running

```bash
# Production-style server (uvicorn, no reload)
uv run --directory backend halo serve
# → http://localhost:8000  (serves API + frontend/dist/ SPA)

# Development server (hot reload)
make serve-reload

# Interactive AI REPL
uv run --directory backend halo
uv run --directory backend halo -m "book me a facial at 3pm friday"
```

---

## Database

```bash
make db-upgrade                            # apply pending migrations
make db-migrate MSG="add column x"         # autogenerate new migration
make db-downgrade                          # roll back one migration
make db-reset                              # downgrade base → upgrade head
make db-init                               # DROP + CREATE + migrate (destructive)
```

---

## Testing

Tests run against an **isolated database on port 5433** (never port 5432).

```bash
make test-fresh        # spin up test DB → migrate → full suite → tear down

# Incremental
make test-db-up
make test-db-migrate
make test              # full suite
make test-unit         # unit tests only (no DB)
make test-integration  # integration tests only
make test-cov          # with coverage report
make test-db-down
```

See [AGENTS.md](../AGENTS.md) for testing rules (ALL_TABLES invariant, DSN rules, fixture internals).

---

## Code Quality

```bash
make lint              # ruff check src/ tests/
make lint-fix          # ruff check --fix
make format            # ruff format
make check             # lint + format + test
```

Pre-commit hooks run ruff check + format on every commit.

---

## Architecture

```
src/halo/
├── agent/          # pydantic-ai Agent, factory, prompts/, tools/
├── api/            # FastAPI app, routes/ (17), models/ (17), ws/, deps.py
├── cli/            # Click entrypoints
├── domain/         # 14 bounded contexts (appointments, chat, customers, …)
├── infrastructure/ # database.py, orm.py, mixin.py
├── integrations/   # meta/ (WhatsApp/Messenger), storage/ (S3)
└── settings.py
```

For full architecture notes, naming conventions, ORM patterns, and agent tool design see [AGENTS.md](../AGENTS.md).
