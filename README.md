# Halo — Human AI Loop Operations

AI-powered appointment platform for multi-outlet service businesses. Customers book, reschedule, and cancel via natural language chat — while keeping a human always one tap away when the AI can't resolve something.

---

## The Problem

Running a service business means fielding the same questions hundreds of times a week: *"Is 3pm on Thursday available?", "Can I move my appointment?", "Which therapist does the deep tissue?"* Staff spend a disproportionate amount of their time on scheduling logistics that could be handled automatically — but fully handing that off to a bot risks a poor experience the moment a customer has an unusual request.

The result is a false choice: automate and lose quality, or staff up and cap your margins.

## What Halo Does

Halo resolves this with a three-layer model:

**1 — AI Front Desk**
Customers message on WhatsApp, Messenger, or the web widget. Halo's AI agent handles the full booking workflow: it understands what the customer wants, checks real availability across employees and services, creates or modifies appointments, and confirms — all in natural conversation, without any human involvement.

**2 — Human-in-the-Loop**
When the AI encounters something it can't confidently resolve — a complex request, an upset customer, an edge case — it escalates to your team. Staff get a real-time notification with a structured handover summary: what the customer wants, what the agent tried, and why it got stuck. A staff member claims the conversation, replies directly, and hands control back to the AI when done. The customer experiences a seamless handoff.

**3 — Operations Backend**
Behind the chat is a full multi-outlet management layer: employee schedules and availability rules, service catalogue, business closures, customer records with AI-generated insights, and outbound blast campaigns to customer segments across messaging platforms.

## Who It's For

Appointment-driven service businesses that operate across multiple locations and channels — beauty and wellness, physiotherapy, personal training, dental groups, tutoring centres, auto-detailing franchises, and more. The demo instance is "Glow Spa", a fictional two-outlet spa in Kuala Lumpur, but the platform is fully generic: swap the seed data and system prompt, and Halo runs for any service business.

## How "Human AI Loop Operations" Works

```
Customer message
      ↓
   AI agent
  handles it?
   ↙      ↘
 Yes        No
  ↓          ↓
Booked    Escalate → Staff reply
              ↓
         Return to AI
```

The loop never breaks. Every conversation either resolves automatically or passes cleanly to a human and back — with full context preserved at every handoff.

---

## Stack

| Layer | Technology |
|---|---|
| AI agent | pydantic-ai · Azure OpenAI / DeepSeek |
| API | FastAPI · SQLAlchemy 2.x async · asyncpg |
| Database | PostgreSQL 17 |
| Blast dispatch | DBOS |
| Meta integration | WhatsApp / Messenger / Instagram webhooks · APScheduler |
| Frontend | React 19 · Vite · TanStack Query · FullCalendar |
| Package manager | uv |

---

## Quick Start

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 20+, Docker

```bash
# 1. Clone and install
git clone <repo>
cd booking-agent
uv sync --directory backend --group dev

# 2. Start dev PostgreSQL
docker compose up -d

# 3. Configure environment
cp backend/.env.example backend/.env
# Edit backend/.env — minimum required:
#   HALO__LLM_PROVIDER=azure_openai (or deepseek)
#   HALO__AZURE_OPENAI__ENDPOINT / API_KEY / MODEL
#   HALO__AUTH__SECRET_KEY=<random string>
#   HALO__POSTGRES__* (defaults work with docker compose up)

# 4. Apply migrations and seed demo data
uv run --directory backend alembic upgrade head
uv run --directory backend halo seed

# 5. Create an admin user
uv run --directory backend halo create-admin-user

# 6. Build the frontend and start the server
make frontend-build
make serve
# Admin SPA  → http://localhost:8000
# Chat widget → http://localhost:8000/chat
```

For hot-reload during development:

```bash
# Terminal 1 — backend
make serve-reload

# Terminal 2 — frontend (Vite dev server with API proxy)
make frontend-dev   # → http://localhost:3000
```

---

## Environment Variables

All variables use the `HALO__` prefix with `__` as the nested delimiter.
Copy `backend/.env.example` to `backend/.env` and fill in:

```bash
HALO__LLM_PROVIDER=azure_openai          # or "deepseek"

# Azure OpenAI (if LLM_PROVIDER=azure_openai)
HALO__AZURE_OPENAI__ENDPOINT=
HALO__AZURE_OPENAI__API_KEY=
HALO__AZURE_OPENAI__API_VERSION=2025-04-01-preview
HALO__AZURE_OPENAI__MODEL=

# DeepSeek (if LLM_PROVIDER=deepseek)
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

---

## CLI

```bash
uv run --directory backend halo                  # interactive AI REPL
uv run --directory backend halo -m "book me..."  # single message
uv run --directory backend halo serve            # start FastAPI server
uv run --directory backend halo seed             # seed Glow Spa demo data (idempotent)
uv run --directory backend halo db-init          # DROP + CREATE + migrate (destructive)
uv run --directory backend halo create-admin-user
```

Or via Make shortcuts: `make serve`, `make seed`, `make cli`

---

## Development

### Code quality

```bash
make lint          # ruff check
make lint-fix      # ruff check --fix
make format        # ruff format
make check         # lint + format + test
```

### Database migrations

```bash
make db-migrate MSG="add column x to table y"   # autogenerate migration
make db-upgrade                                  # apply pending migrations
make db-downgrade                                # roll back one migration
make db-reset                                    # downgrade base → upgrade head
```

### Frontend API client

The TypeScript API client in `frontend/src/api/generated/` is generated from a static OpenAPI spec — no running server required:

```bash
make orval          # generate-openapi → regenerate TS client
```

Commit the result. CI verifies the client is up to date on every PR.

---

## Testing

Tests run against an **isolated test database on port 5433** (separate from dev on 5432).

```bash
# One-shot from scratch
make test-fresh     # spin up test DB → migrate → run all tests → tear down

# Incremental workflow
make test-db-up        # start test Postgres container
make test-db-migrate   # apply Alembic migrations to test DB
make test              # run full suite
make test-unit         # unit tests only (no DB needed)
make test-integration  # integration tests only
make test-cov          # with coverage report
make test-db-down      # tear down test container
```

---

## Docker

Single-container build — frontend is compiled into the image and served by uvicorn.

```bash
# Build
docker build -t halo .

# Run (requires external Postgres and .env)
docker run --env-file backend/.env -p 8000:8000 halo
```

The image is also built and pushed to `ghcr.io` on every push to `main` via the [Deploy workflow](.github/workflows/deploy.yml).

---

## Project Layout

```
booking-agent/
├── backend/                  # Python package (uv managed)
│   ├── src/halo/
│   │   ├── agent/            # pydantic-ai agent, prompts, tools
│   │   ├── api/              # FastAPI app, routes, models, WebSocket
│   │   ├── cli/              # Click entrypoints
│   │   ├── domain/           # 14 bounded contexts (appointments, chat, …)
│   │   ├── infrastructure/   # database.py, ORM models, mixins
│   │   ├── integrations/     # Meta (WhatsApp/Messenger), S3 storage
│   │   └── settings.py
│   ├── tests/
│   │   ├── unit/             # no I/O, millisecond-fast
│   │   └── integration/      # real DB, real components
│   ├── alembic/              # migrations
│   ├── scripts/              # generate_openapi.py
│   └── pyproject.toml
├── frontend/                 # React 19 + Vite (standalone npm project)
│   └── src/api/generated/    # orval-generated API client (do not edit)
├── .github/workflows/        # CI: ci.yml, test-integration.yml, deploy.yml
├── docker-compose.yml        # dev PostgreSQL (port 5432)
├── docker-compose.test.yml   # test PostgreSQL (port 5433, tmpfs)
├── Dockerfile                # multi-stage build
└── Makefile                  # all canonical commands
```

---

## CI

| Workflow | Trigger | What it does |
|---|---|---|
| [CI](.github/workflows/ci.yml) | push / PR | lint, format, unit tests, verify generated API client, frontend build |
| [Integration Tests](.github/workflows/test-integration.yml) | push / PR | spin up Postgres, migrate, run integration tests |
| [Deploy](.github/workflows/deploy.yml) | push to main | build multi-arch Docker image, push to ghcr.io |

---

For the full developer reference — architecture, testing rules, naming conventions, ORM patterns — see [AGENTS.md](./AGENTS.md).
