# Local Development

How to run and iterate on the application locally, including hot reload, debugging, and running specific parts of the stack.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Typical dev workflow

Most development involves three running processes:

| Process | Command | Port | Notes |
|---------|---------|------|-------|
| Backend (hot reload) | `make serve-reload` | 8000 | Restarts on Python file changes |
| Frontend dev server | `make frontend-dev` | 5173 | HMR on TypeScript/CSS changes |
| PostgreSQL | `docker compose up -d` | 5432 | Persistent, keep running |

The Vite dev server proxies all `/api/*`, `/ws`, and other backend paths to `http://localhost:8000`, so you only need one base URL (`http://localhost:5173`) when working on the frontend.

If you are working on backend-only changes (API routes, domain logic, CLI), you can skip the frontend dev server and interact with the API directly via curl, HTTPie, or any REST client pointed at `http://localhost:8000`.

---

## Backend: hot reload

```bash
make serve-reload
# or
uvicorn "halo.api.app:create_app" --factory --reload --host 0.0.0.0 --port 8000
```

`--reload` watches for changes in `src/` and restarts the server automatically. There is a brief restart delay (~1-2s) — the frontend dev server will show network errors in the browser during this window, which is expected.

> **Note:** Hot reload does not work for changes to `alembic/` or `.env`. For `.env` changes, restart the server manually. For migration changes, run `make db-upgrade` first, then restart.

---

## Frontend: hot reload

```bash
make frontend-dev
```

Vite provides instant HMR (Hot Module Replacement) for React components, hooks, and CSS. Most changes are visible in the browser within 100-300ms without a full page reload. React state is preserved across HMR updates when possible.

The dev proxy is configured in `frontend/vite.config.ts`:
```typescript
server: {
  proxy: {
    "/app": "http://localhost:8000",
    "/api": "http://localhost:8000",
    "/ws": { target: "ws://localhost:8000", ws: true },
    // ... all other /api/* sub-paths
  }
}
```

---

## CLI agent REPL

The interactive REPL lets you converse directly with the AI booking agent without going through the HTTP or WebSocket layers:

```bash
make cli
# or
uv run --directory backend halo
```

Useful options:

```bash
uv run --directory backend halo -m "What services are available?"   # Single message, then exit
uv run --directory backend halo --dry-run                           # No DB writes, validation only
uv run --directory backend halo --dry-run -m "Book a facial"        # Dry-run single message
```

The REPL maintains conversation history across turns. Type `exit`, `quit`, or `q` to close it, or press `Ctrl+C` / `Ctrl+D`.

---

## Dev toolbar (role switcher)

When `HALO__APP_ENV=dev`, the admin SPA shows a floating `DevToolbar` in the top-right corner. It lets you switch between user roles (ADMIN, OUTLET_ADMIN, STAFF) without logging out and back in, which is useful for testing role-based UI behavior. The toolbar is not rendered in production.

---

## Working with the database

### Applying migrations

After pulling changes that include new migration files:

```bash
make db-upgrade
```

### Creating a new migration

After modifying an ORM class in `src/halo/infrastructure/orm/`:

```bash
make db-migrate MSG="add reminder_sent column to appointments"
```

This runs `alembic revision --autogenerate`. Review the generated file in `backend/alembic/versions/` before committing — Alembic's autogenerate is good but not perfect.

> **Important:** All ORM classes must be imported in `src/halo/infrastructure/orm/__init__.py` for Alembic to detect them during autogenerate. If you add a new ORM class and don't import it there, the migration will be empty.

### Resetting to a clean state

```bash
make db-reset   # Roll back all migrations, then re-apply (preserves DB, destructive data)
make db-init    # Drop and recreate the database entirely (most destructive)
make seed       # Re-seed Glow Spa demo data after a reset
```

### Viewing the database

Any PostgreSQL client works. The docker-compose defaults:

| Setting | Value |
|---------|-------|
| Host | `localhost` |
| Port | `5432` |
| User | `booking` |
| Password | `booking` |
| Database | `booking` |

```bash
# psql
psql postgresql://booking:booking@localhost:5432/booking

# Or with a GUI tool like TablePlus, DBeaver, etc.
```

---

## Running specific parts of the stack

### Backend only (no frontend)

Start the backend and interact via the API:

```bash
make serve-reload
curl http://localhost:8000/api/services
```

The FastAPI auto-generated docs are available at:
- `http://localhost:8000/docs` (Swagger UI)
- `http://localhost:8000/redoc` (ReDoc)

### Frontend against a remote backend

Point the Vite proxy at a different backend URL by setting `VITE_API_BASE` or modifying `vite.config.ts` locally (do not commit proxy changes).

### Tests only (no servers needed)

Unit tests have no external dependencies:

```bash
make test-unit
```

Integration tests need the test DB:

```bash
make test-db-up
make test-db-migrate
make test-integration
make test-db-down
```

---

## Environment variable tips

- The `.env` file is in `backend/.env`, not the repo root. It is gitignored.
- When `HALO__APP_ENV=dev`, `auth.cookie_secure` is automatically set to `False` (no HTTPS required).
- You can override any setting temporarily via a shell environment variable without editing `.env`:
  ```bash
  HALO__LLM_PROVIDER=deepseek make serve-reload
  ```
- The `HALO__AUTH__SECRET_KEY` can be any string for local dev — it just needs to be non-empty.

---

## Regenerating the API client

After changing any backend route or request/response model, regenerate the TypeScript API client:

```bash
make orval
```

This patches the FastAPI app to skip DBOS initialization, calls `app.openapi()` directly (no server needed), writes `frontend/openapi.json`, then runs orval to regenerate `frontend/src/api/generated/api.ts`. The CI check will fail if this file is out of date.
