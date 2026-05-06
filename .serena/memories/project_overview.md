# Booking Agent — Project Overview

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
- `uv run booking-agent` — interactive REPL
- `uv run booking-agent -m "..."` — single message mode
- `uv run booking-agent serve` — FastAPI via uvicorn
- `uv run booking-agent seed` — seed demo data
- `uv run booking-agent db-init` — DROP+CREATE DB + migrate (destructive!)
- `uv run booking-agent create-admin-user` — interactive admin creation

**Environment:**
- Prefix `BOOKING_AGENT__`, nested delimiter `__`
- Key vars: `LLM_PROVIDER`, `AZURE_OPENAI__*`, `DEEPSEEK__*`, `POSTGRES__*`, `TIMEZONE`, `APP_ENV`, `AUTH__SECRET_KEY`
- `.env` loaded relative to CWD — always run from project root
