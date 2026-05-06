# Suggested Commands

## Development
```bash
uv sync --group dev                    # install all deps
docker compose up -d                   # start dev PostgreSQL (port 5432)
uv run alembic upgrade head            # apply migrations (dev DB)
uv run booking-agent seed              # seed demo data
make serve-reload                      # uvicorn --reload (hot reload)
```

## Testing
```bash
make test-db-up                        # start test Postgres (port 5433)
make test-db-migrate                   # apply migrations to test DB
make test                              # run full suite
make test-unit                         # unit tests only
make test-integration                  # integration tests only
make test-cov                          # with coverage
make test-fresh                        # test-db-reset + test + test-db-down
uv run pytest tests/test_chat_dao.py   # specific test file
```

## Linting & Formatting
```bash
uv run ruff check src/ tests/          # lint
uv run ruff check --fix src/ tests/    # lint + auto-fix
uv run ruff format src/ tests/         # format
uv run ruff format --check src/ tests/ # format check
uv run ty check                        # type check
uv run pre-commit run --all-files      # all hooks
make check                             # lint + format + typecheck + test
```

## Database
```bash
make db-migrate MSG="description"      # create new migration
make db-reset                          # downgrade base + upgrade head (destructive!)
```

## Frontend
```bash
make orval                             # regenerate API client (server must be running)
make frontend-build                    # build frontend
```

## System (Darwin)
```bash
git status / git diff / git log
ls, find, grep, cat
```
