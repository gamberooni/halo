# Commands

All canonical project commands. This is the reference for every meaningful operation you will need as a contributor.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Backend commands

All backend commands use `uv run --directory backend` to ensure they run in the correct working directory with the correct virtual environment. The `--directory backend` flag is critical — without it, settings will fail to load because `.env` is resolved relative to the current working directory.

The Makefile wraps all common commands so you do not need to memorize the full `uv run --directory backend ...` syntax.

### Running the application

```bash
make serve          # Start FastAPI via uvicorn (production mode, no reload)
make serve-reload   # Start FastAPI with --reload (hot reload on file changes, dev only)
make cli            # Open interactive REPL (AI booking agent)
```

For a single-message CLI invocation (useful for scripting or quick tests):

```bash
uv run --directory backend halo -m "Book a 60-minute facial for tomorrow at 2pm"
```

For dry-run mode (validation runs but no DB writes):

```bash
uv run --directory backend halo --dry-run
uv run --directory backend halo --dry-run -m "Cancel appointment abc123"
```

### Database

```bash
make db-upgrade              # Apply all pending Alembic migrations (dev DB, port 5432)
make db-migrate MSG="..."    # Generate a new migration from ORM changes
make db-downgrade            # Roll back one migration
make db-reset                # Roll back ALL migrations then re-apply (destructive — dev only)
make db-init                 # DROP and recreate the database, then migrate (very destructive)
make seed                    # Seed Glow Spa demo data (idempotent)
```

> **`db-init` details:** Uses psycopg2 (sync) connecting to `template1`. Terminates active connections, drops and recreates the database, then runs `alembic upgrade head`. Requires the PostgreSQL user to have `CREATEDB` privilege.

Creating a new admin user interactively:

```bash
uv run --directory backend halo create-admin-user
```

### Linting and formatting

```bash
make lint        # Run ruff check on src/ and tests/
make lint-fix    # Run ruff check --fix (auto-fix safe violations)
make format      # Run ruff format on src/ and tests/
make check       # Run lint + format check + full test suite (mirrors CI)
```

Pre-commit hooks run ruff check and ruff format automatically on staged files. To run all hooks manually:

```bash
uv run --directory backend pre-commit run --all-files
```

### Testing

See [Testing Strategy](testing.md) for the full test workflow. Quick reference:

```bash
make test-db-up        # Start the test PostgreSQL container (port 5433, in-memory tmpfs)
make test-db-migrate   # Apply migrations to the test DB
make test              # Run the full test suite against the test DB
make test-unit         # Run unit tests only (no DB required)
make test-integration  # Run integration tests only (requires test DB)
make test-cov          # Run tests with coverage report
make test-db-down      # Stop and remove the test DB container
make test-fresh        # One-shot: reset test DB + run tests + tear down
```

Running a specific test file or test class:

```bash
uv run --directory backend pytest tests/test_chat_dao.py
uv run --directory backend pytest tests/test_chat_dao.py::TestConflictDetection
uv run --directory backend pytest tests/integration/ -v
```

---

## Frontend commands

```bash
make frontend-install  # npm install in frontend/
make frontend-dev      # Start Vite dev server (http://localhost:5173, proxies /api/* to :8000)
make frontend-build    # Production build → frontend/dist/
make frontend-test     # Run Vitest (single-run, as in CI)
```

Or from the `frontend/` directory directly:

```bash
npm run dev        # Vite dev server
npm run build      # tsc + vite build
npm test           # vitest run (single pass)
npm run test:watch # vitest (watch mode, for active development)
npm run lint       # eslint
```

### Regenerating the API client

The frontend TypeScript types are auto-generated from the backend's OpenAPI schema. After changing any API route (adding, removing, or modifying endpoints or their request/response models), regenerate the client:

```bash
make orval
```

This runs two steps:
1. `make generate-openapi` — imports the FastAPI app without starting a server and dumps `frontend/openapi.json`
2. `npm run orval` — reads `frontend/openapi.json` and regenerates `frontend/src/api/generated/api.ts`

The CI pipeline verifies that the generated file matches the committed version — if you change API routes without regenerating, CI will fail.

---

## Full CI equivalent

To run exactly what CI runs locally before pushing:

```bash
make check          # lint + format + unit tests
make test-fresh     # integration tests with a fresh test DB
make orval          # verify generated client is up-to-date
make frontend-build # verify frontend builds cleanly
```
