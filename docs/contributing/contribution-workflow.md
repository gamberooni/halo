# Contribution Workflow

How to propose, develop, review, and merge changes.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Branch strategy

Work in feature branches off `main`. Branch names should be descriptive:

```
feat/add-leave-calendar-view
fix/appointment-conflict-with-dst
refactor/extract-customer-dedup-service
chore/update-fullcalendar-dependency
```

There is no separate `develop` or `staging` branch — `main` is the source of truth and deploys to production automatically on merge (via `deploy.yml`).

---

## Before you push

Run the full check suite locally to avoid CI failures:

```bash
make check           # lint + format check + unit tests
make test-fresh      # full integration test suite (fresh test DB)
make orval           # regenerate and verify the TypeScript API client
make frontend-build  # verify the frontend builds cleanly
```

For backend-only changes, `make check` is sufficient. For frontend-only changes that don't touch API routes, you can skip `make orval`.

---

## CI pipeline

Every push and pull request runs two CI workflows:

### `ci.yml` (fast, ~2-3min)

Runs on push/PR to `main`. Steps:

1. `uv lock --check` — verify lockfile is up to date
2. `uv sync --directory backend --group dev`
3. `ruff check src/ tests/` — lint
4. `ruff format --check src/ tests/` — format
5. `pytest tests/unit/` — unit tests (no DB)
6. `make generate-openapi` — dump OpenAPI schema
7. Verify `frontend/openapi.json` matches the committed version (`git diff --exit-code`)
8. Frontend lint (`npm run lint`)
9. Frontend build (`npm run build`)
10. Frontend tests (`npm test`)

### `test-integration.yml` (slower, ~5min)

Runs on push/PR. Starts a PostgreSQL 17 service container (port 5433, tmpfs), applies migrations, runs `pytest tests/integration/`.

---

## Making changes to the API

When you add, remove, or change an API endpoint or its request/response model:

1. Make the backend change
2. Run `make orval` to regenerate `frontend/src/api/generated/api.ts`
3. Update any frontend code that imports from `generated/api.ts` if types changed
4. Commit both the backend change and the regenerated `openapi.json` + `api.ts` in the same commit

CI will fail with a diff error if you push an API change without regenerating the client.

---

## Making changes to the database schema

When you add, modify, or remove ORM classes:

1. Edit the ORM class in `src/halo/infrastructure/orm/`
2. Ensure the class is imported/re-exported from `src/halo/infrastructure/orm/__init__.py` (required for Alembic autogenerate)
3. Generate a migration: `make db-migrate MSG="describe the change"`
4. Review the generated migration in `backend/alembic/versions/` — verify it looks correct
5. Apply the migration to the dev DB: `make db-upgrade`
6. Apply the migration to the test DB: `make test-db-migrate`
7. Update `tests/_tables.py` if you added or removed a table (see [Testing Strategy](testing.md) — Critical Rules)
8. Run the full test suite: `make test`

Commit the ORM changes, migration file, and `tests/_tables.py` update in the same commit.

---

## Commit message style

Use conventional commit-style messages with an imperative verb. Keep the first line under 72 characters:

```
add employee leave calendar integration
fix appointment conflict detection across DST boundary
refactor customer dedup into dedicated service
chore: update sqlalchemy to 2.0.36
test: add integration tests for blast opt-out flow
```

For larger changes, include a body explaining the why:

```
refactor customer dedup into dedicated service

The dedup logic was duplicated between the webhook handler and the
API route. Extracting it into CustomerService.find_or_create() makes
the dedup behavior consistent and testable in isolation.
```

---

## Pull request checklist

Before requesting review:

- [ ] All CI checks pass (both `ci.yml` and `test-integration.yml`)
- [ ] `make orval` was run if any API routes changed
- [ ] `make test-db-migrate` was run and integration tests pass if schema changed
- [ ] `tests/_tables.py` updated if a new table was added
- [ ] New service/DAO code has corresponding integration tests
- [ ] New agent tools have corresponding unit tests
- [ ] No hardcoded credentials or real environment values in code or tests

---

## Updating dependencies

### Python

```bash
uv add --directory backend <package>         # add a runtime dependency
uv add --directory backend --dev <package>   # add a dev dependency
uv lock --directory backend                  # regenerate lockfile
```

Always commit `uv.lock`. The CI pipeline runs `uv lock --check` to verify the lockfile matches `pyproject.toml`.

### Node.js

```bash
cd frontend
npm install <package>        # add a runtime dependency
npm install --save-dev <pkg> # add a dev dependency
```

Always commit `package-lock.json`.

> **Note:** The Dockerfile build uses `npm ci --legacy-peer-deps`. If a new package introduces peer dependency warnings during local install, the Docker build may require this flag. This is a known quirk of the frontend dependency tree.
