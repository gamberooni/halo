# Project Layout

Annotated directory tree for both the Python backend and TypeScript frontend.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Repository root

```
booking-agent/
├── backend/                  # Python FastAPI application
├── frontend/                 # React 19 admin SPA + customer chat widget
├── docker-compose.yml        # Dev PostgreSQL 17 (port 5432, persistent volume)
├── docker-compose.test.yml   # Test PostgreSQL 17 (port 5433, tmpfs — no persistence)
├── Dockerfile                # Multi-stage build (Node → Python, single container)
├── .dockerignore
├── Makefile                  # All canonical commands
├── AGENTS.md                 # Developer and agent reference (primary dev guide)
├── CONTRIBUTING.md           # This contributing guide
└── docs/contributing/        # Subdocs (this directory)
```

The `Makefile` at the root is the single source of truth for all commands. Prefer `make <target>` over raw `uv run ...` or `npm ...` invocations.

---

## Backend layout (`backend/`)

```
backend/
├── src/
│   └── halo/                 # All application source code
│       ├── agent/            # pydantic-ai Agent, tools, prompts, guardrails
│       ├── api/              # FastAPI app factory, 17 route modules, WebSocket
│       ├── cli/              # Click entrypoints (REPL, serve, seed, db-init, create-admin-user)
│       ├── domain/           # 14 bounded contexts — the core business logic
│       ├── infrastructure/   # Database connection, 26 ORM classes, BaseEntityMixin
│       ├── integrations/     # External service clients (Meta/WhatsApp, S3)
│       ├── settings.py       # pydantic-settings config (all env vars)
│       ├── exceptions.py     # Error hierarchy (HaloError, NotFoundError, ConflictError, ...)
│       └── deps.py           # BookingDeps dataclass (agent dependency container)
├── tests/
│   ├── _tables.py            # Canonical ALL_TABLES constant for TRUNCATE (single source of truth)
│   ├── conftest.py           # Root fixtures: db, session, all DAO and service fixtures
│   ├── unit/                 # 12 files — no I/O, pure logic tests
│   └── integration/          # 37+ files — real DB on port 5433
│       └── conftest.py       # HTTP client fixtures (client, auth_client) + DI override
├── alembic/
│   ├── env.py                # Alembic env — overrides sqlalchemy.url from TEST_ALEMBIC_URL if set
│   └── versions/             # Migration files (auto-generated, always committed)
├── alembic.ini               # prepend_sys_path = src (required for ORM autogenerate)
├── scripts/
│   └── generate_openapi.py   # Dumps openapi.json without starting a server
├── pyproject.toml            # All config: dependencies, ruff, pytest, hatchling entry points
├── uv.lock                   # Lockfile — always committed, never manually edited
└── .env.example              # Template for backend/.env
```

### Agent subsystem (`src/halo/agent/`)

```
agent/
├── factory.py        # create_agent() — wires model + prompts + tools
├── _models.py        # AzureModelConfig, DeepSeekModelConfig typed config objects
├── _error.py         # _friendly_error() — translates exceptions to LLM-readable strings
├── guardrails.py     # Input injection detection, output PII scrubbing
├── prompts/
│   ├── system.md     # Main system prompt (uses {shop_name}, {today_date}, {timezone})
│   ├── dry_run.md    # Appended when --dry-run is active
│   └── pain_points.md
└── tools/
    ├── _registry.py  # register_tools() — wires tool groups onto the Agent
    ├── availability.py
    ├── booking.py
    ├── chat.py
    ├── customers.py
    ├── employees.py
    └── services.py
```

### API layer (`src/halo/api/`)

```
api/
├── app.py            # create_app() — FastAPI factory with lifespan, middleware, routes
├── deps.py           # Dependency injection: get_db, get_current_user, require_admin, etc.
├── routes/           # 17 route modules (appointments, auth, availability, blasts, ...)
├── models/           # 17 Pydantic request/response models (AppointmentOut, EmployeeCreate, ...)
└── ws/
    └── chat.py       # WebSocket handler for the customer chat widget
```

### Domain layer (`src/halo/domain/`)

Each bounded context typically contains `dao.py`, `models.py`, and `service.py`. Some also have `_dispatch.py` (blasts), `scheduler.py` (not here — that's in integrations), or `_parser.py`.

```
domain/
├── appointments/     # Appointment lifecycle: create, confirm, cancel, update, conflict detection
├── auth/             # Users (ADMIN, OUTLET_ADMIN, STAFF), JWT issuance/validation, bcrypt
├── availability/     # Availability rules, overrides, employee schedules, slot resolution
├── blasts/           # Broadcast campaigns, recipients, delivery tracking, opt-outs (DBOS)
├── chat/             # Conversations, messages, platform routing, Human-in-the-Loop escalation
├── closures/         # Business closure records per outlet
├── customers/        # Customer CRUD, dedup, AI insights, notes, merge suggestions
├── employees/        # Employee CRUD, service assignments, outlet assignments
├── leaves/           # Employee leave records (annual, sick, emergency)
├── outlets/          # Outlet/branch CRUD, employee-outlet and outlet-service mappings
├── services/         # Service catalog (name, description, duration_minutes)
├── smart_booking/    # Intelligent booking: find available employees, book-any orchestration
└── templates/        # Meta WhatsApp template bindings, reply snippet library
```

### Infrastructure (`src/halo/infrastructure/`)

```
infrastructure/
├── database.py       # Database dataclass — connection management, session factory
├── mixin.py          # BaseEntityMixin — created_at + updated_at columns
└── orm/
    ├── __init__.py   # Re-exports all 26 ORM classes (required for Alembic autogenerate)
    └── *.py          # One file per domain concept: appointments.py, users.py, etc.
```

---

## Frontend layout (`frontend/`)

```
frontend/
├── src/
│   ├── api/
│   │   ├── axios-instance.ts     # Axios instance with Bearer interceptor + 401 redirect
│   │   └── generated/
│   │       └── api.ts            # Orval-generated types + function stubs (DO NOT EDIT)
│   ├── assets/                   # Static fonts and images
│   ├── components/
│   │   ├── DevToolbar.tsx        # Dev-only role switcher (visible when app_env=dev)
│   │   └── ui/                   # shadcn/ui primitives (button, card, table, dialog, ...)
│   ├── lib/
│   │   ├── auth.tsx              # AuthContext — JWT + user state, localStorage persistence
│   │   ├── outletContext.tsx     # OutletContext — selected outlet, persisted across sessions
│   │   ├── appConfig.tsx         # AppConfigContext — app_env flag from /api/app/config
│   │   ├── queryClient.ts        # TanStack Query client config
│   │   ├── useSSE.ts             # Admin notifications via Server-Sent Events
│   │   ├── useWebSocket.ts       # Customer chat WebSocket with streaming and reconnect logic
│   │   ├── constants.ts          # Shared constants (POLL_INTERVAL_MS, etc.)
│   │   └── utils.ts              # cn(), extractApiError(), and other shared utilities
│   ├── pages/
│   │   ├── admin/                # Admin SPA (appointments, employees, customers, blasts, ...)
│   │   ├── chat/                 # Customer chat widget (separate Vite entry point)
│   │   ├── outlet/               # Outlet-scoped views (appointments, availability, ...)
│   │   └── staff/                # Staff views (own appointments)
│   ├── test/
│   │   └── setup.ts              # Vitest global setup (polyfills for ResizeObserver, etc.)
│   └── types/
│       ├── chat.ts               # Chat message types
│       ├── models.ts             # Shared domain model types
│       └── platform.ts           # Platform enum (WHATSAPP, MESSENGER, INSTAGRAM)
├── index.html                    # Entry point for admin SPA
├── chat.html                     # Entry point for customer chat widget (separate build)
├── vite.config.ts                # Vite config: plugins, proxy, manual chunks, test config
├── tsconfig.json
├── tsconfig.app.json             # strict, noUnusedLocals, noUnusedParameters, es2023
├── components.json               # shadcn/ui config (style: radix-nova)
├── package.json
└── openapi.json                  # Static OpenAPI spec snapshot (generated by make generate-openapi)
```

### Two Vite entry points

The frontend has two separate HTML entry points, both built by `make frontend-build`:

1. **`index.html`** → `src/pages/admin/App.tsx` — the admin SPA with full routing (admin, outlet, staff shells)
2. **`chat.html`** → `src/pages/chat/main.tsx` — the customer-facing chat widget, deployed as a separate embeddable page

Both are served by the FastAPI backend's SPA fallback route in production.
