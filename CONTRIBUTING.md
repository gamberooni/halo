# Contributing to Halo

Halo is an AI-powered appointment platform for multi-outlet service businesses. It provides three integrated layers: an AI front desk that handles bookings via WhatsApp, Messenger, Instagram, or a web chat widget; a human-in-the-loop escalation system for complex cases; and a full operations backend with a React admin SPA. The demo fixture is "Glow Spa," a fictional two-outlet spa in Kuala Lumpur used for local development and seeded test data.

The codebase is a monorepo with two distinct stacks: a **Python 3.12 backend** (FastAPI + pydantic-ai + SQLAlchemy async + PostgreSQL 17) and a **TypeScript + React 19 frontend** (Vite + shadcn/ui + Tailwind CSS v4). They are built and deployed together as a single Docker container where the Python process serves the pre-built frontend as static files.

All backend tooling is managed by [uv](https://docs.astral.sh/uv/), a fast Python package manager. You do not need to activate a virtual environment manually — `uv run` handles it. All commands that touch the backend must be run with `--directory backend` to ensure settings are loaded from the correct working directory.

## Environment Setup

### Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12+ | [python.org](https://www.python.org/downloads/) or `pyenv` |
| Node.js | 20+ | [nodejs.org](https://nodejs.org/) or `nvm` |
| uv | latest | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Docker | latest | [docker.com](https://www.docker.com/get-started/) |

### Step 1 — Clone and install dependencies

```bash
git clone <repo-url>
cd booking-agent

# Backend (Python)
uv sync --directory backend --group dev

# Frontend (TypeScript)
cd frontend && npm install && cd ..
```

### Step 2 — Start PostgreSQL

The development database runs on port 5432 via Docker Compose:

```bash
docker compose up -d
```

This starts a PostgreSQL 17 container with a persistent named volume. It will continue running in the background until you explicitly stop it with `docker compose down`.

### Step 3 — Configure environment variables

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and fill in the required values. The file uses the `HALO__` prefix with `__` as the nested delimiter. See the [Configuration System](docs/contributing/configuration.md) doc for a full variable reference.

The minimum required variables for local development are:

```bash
# LLM provider — choose one
HALO__LLM_PROVIDER=azure_openai
HALO__AZURE_OPENAI__ENDPOINT=https://<your-resource>.openai.azure.com/
HALO__AZURE_OPENAI__API_KEY=<your-key>
HALO__AZURE_OPENAI__MODEL=<deployment-name>

# OR use DeepSeek
HALO__LLM_PROVIDER=deepseek
HALO__DEEPSEEK__API_KEY=<your-key>
HALO__DEEPSEEK__BASE_URL=https://api.deepseek.com/v1
HALO__DEEPSEEK__MODEL=deepseek-chat

# Database (matches docker-compose.yml defaults)
HALO__POSTGRES__HOST=localhost
HALO__POSTGRES__PORT=5432
HALO__POSTGRES__USER=booking
HALO__POSTGRES__PASSWORD=booking
HALO__POSTGRES__DATABASE=booking

# Auth
HALO__AUTH__SECRET_KEY=<any-random-string-for-dev>
HALO__APP_ENV=dev
```

> **Important:** The `.env` file is loaded relative to the current working directory. Always run backend commands with `--directory backend` (or use the Makefile targets, which handle this automatically).

### Step 4 — Apply database migrations

```bash
uv run --directory backend alembic upgrade head
```

Or via Make:

```bash
make db-upgrade
```

### Step 5 — Seed demo data

```bash
make seed
```

This populates the database with the Glow Spa demo fixture: services, employees, outlets, customers, appointments, and more. The seed command is idempotent — running it multiple times is safe.

### Step 6 — Verify the setup

Start the backend:

```bash
make serve-reload
```

In a separate terminal, start the frontend dev server:

```bash
make frontend-dev
```

The admin SPA will be available at `http://localhost:5173`. The API runs at `http://localhost:8000`. The Vite dev server proxies all `/api/*` and `/ws` requests to the backend automatically.

To test the CLI agent directly:

```bash
make cli
```

This opens an interactive REPL where you can converse with the AI booking agent.

## Documentation

- [Commands](docs/contributing/commands.md) — all build, run, test, lint, and database commands
- [Project Layout](docs/contributing/project-layout.md) — annotated directory tree for both stacks
- [Architecture](docs/contributing/architecture.md) — subsystems, data flow, key abstractions
- [Configuration System](docs/contributing/configuration.md) — all environment variables and settings
- [Local Development](docs/contributing/local-development.md) — dev server, debugging, hot reload
- [API Design Conventions](docs/contributing/api-conventions.md) — route structure, validation, error responses
- [Code Style & Conventions](docs/contributing/code-style.md) — naming, imports, formatting rules
- [Design Patterns & Techniques](docs/contributing/design-patterns.md) — DAO/Service/Domain patterns, DI, dry-run
- [Testing Strategy](docs/contributing/testing.md) — test layout, fixtures, DB isolation, critical rules
- [Contribution Workflow](docs/contributing/contribution-workflow.md) — branches, CI gates, PR process
- [Gotchas & Sharp Edges](docs/contributing/gotchas.md) — known traps and non-obvious behaviors
