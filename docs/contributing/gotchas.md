# Gotchas & Sharp Edges

Known traps, non-obvious behaviors, and tech debt to be aware of when contributing.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Always use `--directory backend` for backend commands

The `settings.py` loader resolves `.env` relative to the current working directory. If you run `uv run halo ...` from the repo root instead of from `backend/`, the `.env` file won't be found and the app will start with missing/default settings.

```bash
# Wrong — runs from repo root, .env not found
uv run halo serve

# Correct — or just use the Makefile targets which handle this
uv run --directory backend halo serve
make serve-reload
```

---

## Test DB is always port 5433 — never use port 5432 in tests

The test database runs on port **5433** (a separate Docker container defined in `docker-compose.test.yml`). The development database is on port **5432**.

If a test accidentally connects to port 5432, it will either corrupt development data or silently pass against data that wasn't cleaned up between runs. The `pytest_configure` hook sets the default `TEST_PG_DSN` to port 5433, but if you ever write a test that hard-codes a DSN, it must use port 5433.

---

## TRUNCATE table order matters — deadlock risk

Integration tests truncate all tables before each test. PostgreSQL acquires table-level exclusive locks for `TRUNCATE` in the order the tables are listed. If different concurrent tests list tables in different orders, they will deadlock (the test process hangs indefinitely after collection with no output).

The canonical table list is in `tests/_tables.py` as `ALL_TABLES`. Both `tests/conftest.py` and `tests/integration/conftest.py` import from it. **Never write a TRUNCATE with a different table list** — always import `ALL_TABLES` from `tests/_tables.py`.

When adding a new table, add it to `ALL_TABLES` in `tests/_tables.py` immediately, in the same commit as the migration.

---

## Sessions left open cause TRUNCATE deadlocks

A test that ends without closing its session leaves an `idle in transaction` connection holding locks. The next test's `TRUNCATE` will block waiting for those locks to release, and all subsequent tests will queue behind it.

Always use `async with db.session() as session:` — the context manager closes the session on exit. Never store a raw session across test boundaries or `yield` a session from a fixture without the context manager.

---

## Alembic autogenerate requires ORM classes to be imported

When you create a new ORM class and run `make db-migrate`, Alembic will only detect it if it has been imported somewhere that Alembic's `env.py` can reach. The canonical import point is `src/halo/infrastructure/orm/__init__.py`.

If you define a new ORM class but forget to import it there, `alembic revision --autogenerate` will generate an empty migration with no `op.create_table()` call. The migration will apply silently and the table will never be created.

**Always add your new ORM class to `src/halo/infrastructure/orm/__init__.py`.**

---

## `make test-db-migrate` is a separate step

Running `make db-upgrade` only applies migrations to the development database (port 5432). The test database (port 5433) has its own Alembic run triggered by `make test-db-migrate`. If you create a migration and forget to run `make test-db-migrate`, integration tests will fail with `UndefinedTable` errors.

---

## DBOS blast dispatch must be imported before `DBOS(fastapi=app)`

The blast dispatch module (`src/halo/domain/blasts/_dispatch.py`) uses `@DBOS.workflow()` and `@DBOS.step()` decorators. These decorators register the function with the DBOS runtime. If the module is not imported before `DBOS(config=..., fastapi=app)` is called, the decorators won't register and blast workflows will fail silently.

`app.py` handles this with a lazy import inside `_init_dbos()`. Do not move this import or restructure the initialization order without understanding the DBOS registration lifecycle.

```python
# app.py — do not change this pattern
def _init_dbos(app: FastAPI) -> None:
    from halo.domain.blasts import _dispatch  # noqa: F401 — side-effect import, must come first
    DBOS(config=..., fastapi=app)
```

---

## frontend/dist/ must exist for the SPA fallback route to work

In production (and when using `make serve` locally), FastAPI serves the frontend via a catch-all `/{full_path:path}` route that reads from `frontend/dist/`. If this directory doesn't exist (i.e., you haven't run `make frontend-build`), all browser navigation will 404.

If you are developing backend-only features and don't need the frontend, this is fine — the API routes (`/api/*`) and webhook (`/webhook/meta`) work regardless. But if you need to test the full stack locally without `make frontend-dev`, run `make frontend-build` first.

---

## npm ci --legacy-peer-deps in Docker

The Dockerfile frontend build uses `npm ci --legacy-peer-deps`. This is required due to peer dependency version constraints in the frontend dependency tree (the specific packages involved are not tracked in detail). The same flag may be needed if you encounter peer dep warnings during `npm install` locally, though most developers find `npm install` works without it in the development environment.

---

## Type checking is not yet enforced

`make type-check` is currently a no-op (`@echo "type check..."`), and the corresponding CI step in `ci.yml` is commented out. Static type checking with `ty` is planned but was not yet reliably installable at the time this was written.

Write well-typed Python code (annotate all parameters and return types). Type enforcement will be enabled when `ty` is available.

---

## The `shop_name` setting is the Glow Spa demo identity

`HALO__SHOP_NAME` defaults to `"Glow Spa"` and is injected into the AI agent's system prompt. This is the demo identity for the fictional Glow Spa business used in local development and the seed data. It is not intended to be reconfigured for real business deployments — the platform's identity is Halo, and "Glow Spa" is purely the demo fixture.

---

## `staff_see_all_appointments` is a future-proofing hook

`HALO__AUTH__STAFF_SEE_ALL_APPOINTMENTS` defaults to `True` and is currently always `True`. The setting exists as a future access control hook for potentially restricting STAFF role users to see only their own appointments. Do not build features that depend on this being configurable — treat it as `True` for all current purposes.

---

## `app.py` type ignore comments

`app.py` contains `# type: ignore[arg-type]` on the global exception handler registration. This is a known FastAPI type compatibility issue where the handler signature accepted by `app.add_exception_handler()` doesn't exactly match what the type checker expects. The behavior is correct; the comment suppresses a false positive.

Similarly, the blast dispatch import has `# noqa: F401` because it's an intentional side-effect import (importing the module registers the DBOS decorators) with no direct use of the imported name.

---

## FullCalendar is not tested in rendering

`@fullcalendar/react` is mocked to a simple `<div data-testid="fullcalendar" />` in all frontend tests. The calendar's actual rendering behavior (event positioning, week/month views, drag-and-drop) is not covered by automated tests. Manual testing is required for any FullCalendar-related changes.
