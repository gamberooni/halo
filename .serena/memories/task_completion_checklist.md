# Task Completion Checklist

When a coding task is finished, run these in order:

1. **Lint:** `uv run ruff check src/ tests/` — fix any errors
2. **Format:** `uv run ruff format src/ tests/` — auto-format
3. **Type check:** `uv run ty check` — resolve any errors
4. **Tests:** `make test` — all tests must pass
5. **Quick check:** `make check` — runs lint + format + typecheck + test

### When adding a new DB table:
1. Create the Alembic migration: `make db-migrate MSG="description"`
2. Register ORM model in `src/booking_agent/infrastructure/orm.py`
3. Update `_ALL_TABLES` in `tests/conftest.py` AND `ALL_TABLES` in `tests/integration/conftest.py`
4. Run `make test-db-migrate` to apply to test DB

### When modifying API routes:
- Regenerate frontend client: `make orval` (server must be running)

### Pre-commit:
- `uv run pre-commit run --all-files` — runs ruff check + format only
