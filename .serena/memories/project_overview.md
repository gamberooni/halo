# Halo — Project Overview

**Purpose:** Python FastAPI + CLI + AI agent (pydantic-ai) for booking appointments. Includes a React 19 + Vite admin SPA frontend.

**Tech Stack:**
- Python 3.12, pydantic-ai, FastAPI, SQLAlchemy 2.x async ORM, asyncpg, PostgreSQL 17
- Alembic (migrations), Click (CLI), pydantic-settings (config), hatchling (build)
- DBOS (blast dispatch), APScheduler (Meta integration)
- React 19 + Vite + TanStack Query/Table + FullCalendar (frontend)
- Orval (auto-generated API client)
- uv (package manager)
- Ruff (lint + format), ty (type check), pytest + pytest-asyncio (testing)

**Entrypoints:**
- `uv run halo` — interactive REPL
- `uv run halo -m "..."` — single message mode
- `uv run halo serve` — FastAPI via uvicorn
- `uv run halo seed` — seed demo data
- `uv run halo db-init` — DROP+CREATE DB + migrate (destructive!)
- `uv run halo create-admin-user` — interactive admin creation

**Environment:**
- Prefix `HALO__`, nested delimiter `__`
- Key vars: `LLM_PROVIDER`, `AZURE_OPENAI__*`, `DEEPSEEK__*`, `POSTGRES__*`, `TIMEZONE`, `APP_ENV`, `AUTH__SECRET_KEY`
- `.env` loaded relative to CWD — always run from project root
