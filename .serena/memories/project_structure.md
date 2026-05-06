# Project Structure

```
booking-agent/
├── src/booking_agent/
│   ├── agent/                 # pydantic-ai Agent, factory, prompts/, tools/
│   ├── api/                   # FastAPI app, routes/ (17), models/ (17), ws/, deps.py
│   ├── cli/                   # Click entrypoints (serve, seed, db-init, create-admin-user)
│   ├── domain/                # 14 bounded contexts (appointments, chat, customers, …)
│   ├── infrastructure/        # database.py, orm.py (all ORM classes), mixin.py
│   ├── integrations/          # meta/ (WhatsApp/Messenger), storage/ (S3)
│   ├── deps.py                # shared dependencies
│   └── settings.py            # pydantic-settings config
├── frontend/                  # React 19 + Vite admin SPA
│   └── src/api/generated/     # orval-generated API client (do not edit)
├── tests/
│   ├── conftest.py            # root fixtures + pytest_configure DSN hook
│   ├── unit/                  # no I/O, mock everything
│   ├── integration/conftest.py  # ALL_TABLES + client/auth_client fixtures
│   └── e2e/                   # (future)
├── alembic/env.py             # TEST_ALEMBIC_URL override
├── docker-compose.yml         # dev PostgreSQL (port 5432)
├── docker-compose.test.yml    # test PostgreSQL (port 5433, tmpfs)
├── Makefile                   # canonical commands
└── pyproject.toml             # single source of truth
```

Key architectural notes:
- 14 bounded contexts under `domain/`, each with `dao.py`, `models.py`, `service.py`
- DAOs accept `session: AsyncSession` directly (not `Database`)
- API deps: module-level `_db: Database | None` global in `api/deps.py`
- DBOS blast dispatch must be imported before `DBOS(config=...)` call
- System prompt: `agent/prompts/system.md` with `.format(shop_name=, today_date=, timezone=)`
- Test DB is on port 5433, completely separate from dev DB on 5432
