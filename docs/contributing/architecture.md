# Architecture

How the major subsystems fit together, how data flows through the system, and what design decisions govern the structure.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## System overview

Halo has three primary interaction modes, all sharing the same backend:

1. **CLI REPL / single-message mode** — a developer or operator runs `halo` locally; the AI agent runs in the terminal and can book, cancel, or query appointments.
2. **FastAPI HTTP + WebSocket** — the admin SPA and customer chat widget talk to the backend over REST and WebSocket.
3. **Meta webhook** — WhatsApp/Messenger/Instagram messages arrive at `POST /webhook/meta`; the backend processes them and responds via the Meta Graph API.

All three modes share the same pydantic-ai `Agent`, the same domain services, and the same PostgreSQL database.

---

## Subsystem map

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            External consumers                                │
│  CLI REPL      Admin SPA (React)     Customer chat widget     Meta webhook  │
└────┬──────────────────┬────────────────────┬───────────────────────┬────────┘
     │                  │ HTTP/REST           │ WebSocket             │ HTTPS POST
     │                  ▼                    ▼                       ▼
     │         ┌────────────────────────────────────────────────────────────┐
     │         │              FastAPI app  (api/app.py)                     │
     │         │   17 route modules · WebSocket handler · rate limiter     │
     │         │   Auth middleware (JWT Bearer / ?token=)                  │
     │         └──────────────────────────────┬─────────────────────────────┘
     │                                         │
     ├─────────────────────────────────────────┤
     ▼                                         ▼
┌──────────────────────┐            ┌──────────────────────────────────────────┐
│   pydantic-ai Agent  │            │              Domain layer                │
│   (agent/factory.py) │            │  14 bounded contexts in domain/          │
│                      │            │  appointments · auth · availability ·    │
│  System prompt       │            │  blasts · chat · closures · customers ·  │
│  6 tool groups       │◄──deps────►│  employees · leaves · outlets ·          │
│  19 tools            │            │  services · smart_booking · templates    │
│  Guardrails          │            │                                          │
│  LLM provider        │            │  Each context: DAO + Service + models    │
└──────────────────────┘            └───────────────────┬──────────────────────┘
                                                        │
                                                        ▼
                                    ┌──────────────────────────────────────────┐
                                    │          Infrastructure layer            │
                                    │  Database (SQLAlchemy async + asyncpg)  │
                                    │  26 ORM classes (infrastructure/orm/)   │
                                    │  PostgreSQL 17                          │
                                    └──────────────────────────────────────────┘
                                                        │
                                    ┌───────────────────┴──────────────────────┐
                                    │         Background / async work          │
                                    │  DBOS workflows (blast dispatch)         │
                                    │  APScheduler (appointment reminders)     │
                                    │  Meta webhook BackgroundTasks            │
                                    └──────────────────────────────────────────┘
```

Cross-cutting concerns (touch all subsystems):
- **Settings** (`settings.py`) — read by every subsystem; never use `os.environ` directly
- **Error hierarchy** (`exceptions.py`) — raised in domain/DAO, caught at route or tool boundary
- **Auth** (`domain/auth/`) — JWT validation in `api/deps.py`; affects every protected route

---

## Request lifecycle — HTTP route

A typical authenticated API request flows through these layers:

```
HTTP request
    → FastAPI router (api/routes/appointments.py)
        → Auth dependency (deps.py: get_current_user → require_admin/require_staff)
        → Route handler
            → Service (domain/appointments/service.py: AppointmentService)
                → DAO (domain/appointments/dao.py: AppointmentDAO)
                    → SQLAlchemy AsyncSession
                        → PostgreSQL
                    ← domain model (Appointment)
                ← domain model
            ← domain model (or raises HaloError subclass)
        → Response model (api/models/appointments.py: AppointmentOut.from_domain())
    ← JSON response (or ErrorDetail JSON if HaloError was raised)
```

The global exception handler in `app.py` catches any `HaloError` subclass and converts it to a `{"code": "CONFLICT", "message": "..."}` JSON response with the appropriate HTTP status code.

---

## Request lifecycle — AI agent (CLI or WebSocket)

When a message arrives via the CLI REPL or the customer chat WebSocket:

```
User message
    → Agent runner (pydantic-ai)
        → System prompt (with shop_name, today_date, timezone)
        → Guardrails check (injection detection on input)
        → LLM (Azure OpenAI or DeepSeek)
            → Tool call (e.g., smart_book)
                → BookingDeps injected (AppointmentService, AvailabilityService, ...)
                → SmartBookingService.book()
                    → AvailabilityService.check_slots()
                    → AppointmentService.create()
                        → AppointmentDAO.create()
                ← "Booked! Your facial is confirmed for ..." (str)
            → LLM continues generating response
        → Guardrails check (PII scrub on output)
    ← Final assistant message (str)
```

Tools return plain `str` to the LLM. Internal IDs (appointment IDs, employee IDs) are returned after an `[INTERNAL DATA]` marker, which the system prompt instructs the LLM never to surface to the customer.

---

## Request lifecycle — Meta webhook

Incoming WhatsApp/Messenger/Instagram messages:

```
POST /webhook/meta
    → HMAC-SHA256 signature verification
    → Parse events (_parser.py: parse_webhook_event())
    → BackgroundTask for each event
        → asyncio.Semaphore(5) — max 5 concurrent webhook processing
        → Look up / create Customer
        → Get or create Conversation
        → Human handover check (if HUMAN_ACTIVE, skip agent and route to staff)
        → Opt-out keyword check (STOP/UNSUBSCRIBE → mark opted out)
        → Guardrails input check
        → Run AI agent (same agent as CLI/WebSocket)
        → Send reply via MetaClient
            → Meta Graph API (platform-specific endpoint)
```

---

## Domain layer design

The domain layer is organized into 14 bounded contexts. Each context is self-contained and communicates with others only through service-to-service calls, never by reaching into another context's DAO directly.

**Three object types in every context:**

| Type | Base | Purpose |
|------|------|---------|
| Domain model | `pydantic.BaseModel` | Pure data, no DB coupling; created via `@classmethod new()` |
| DAO | `@dataclass(session: AsyncSession)` | DB read/write; never manages session lifecycle |
| Service | `@dataclass(session: AsyncSession)` | Orchestrates DAOs + other services; is the public API of the context |

The session lifecycle is always managed by the caller (route handler or agent tool), not by the DAO or service. This makes services composable — `SmartBookingService` composes `AvailabilityService`, `AppointmentService`, `CustomerService`, and others, all sharing the same session for a single transaction scope.

ORM rows are mapped to domain models via a module-level `_from_row()` function in each `dao.py`. This keeps ORM SQLAlchemy types out of domain models, which are plain Pydantic objects.

---

## Agent tool groups

The pydantic-ai agent has 19 tools spread across 6 groups. Tool groups can be selectively included or excluded at agent construction time (used by tests and the webhook handler to scope what the agent can do):

| Group | Tools | When used |
|-------|-------|-----------|
| `availability` | check_availability, get_availability_rules | Slot queries |
| `booking` | find_available_employees, smart_book, smart_book_any, create_appointment, cancel_appointment, list_appointments | Core booking flow |
| `employees` | create_employee, list_employees | Staff management |
| `services` | create_service, list_services, search_service | Service catalog |
| `chat` | escalate_to_human, list_outlets, set_outlet | Routing and context |
| `customers` | search_customers | Customer lookup |

---

## LLM provider switching

The LLM provider is controlled by `HALO__LLM_PROVIDER`. Both `azure_openai` and `deepseek` use pydantic-ai's `OpenAIChatModel` via `OpenAIProvider` with the respective `httpx.AsyncClient`. The switch is handled in `agent/factory.py`:

```python
match config:
    case AzureModelConfig():  # HALO__LLM_PROVIDER=azure_openai
        client = AsyncAzureOpenAI(...)
    case DeepSeekModelConfig():  # HALO__LLM_PROVIDER=deepseek
        client = AsyncOpenAI(base_url=..., api_key=...)
model = OpenAIChatModel(config.model, provider=OpenAIProvider(openai_client=client))
```

---

## Background work

### DBOS blast dispatch

Blast campaigns (broadcast messages to groups of customers) use [DBOS](https://docs.dbos.dev/) for durable workflow execution. The `@DBOS.workflow()` and `@DBOS.step()` decorators register the blast dispatch function as a reliable, resumable workflow that persists its state in the same PostgreSQL database.

**Critical initialization order:** the blast dispatch module (`domain/blasts/_dispatch.py`) must be imported before `DBOS(fastapi=app)` is called, otherwise the workflow decorators won't register. `app.py` handles this via a lazy import inside `_init_dbos()`.

### APScheduler reminders

Appointment reminder notifications (WhatsApp templates sent 24h before appointments) are scheduled via APScheduler, initialized in `app.py`'s lifespan when `settings.meta` is configured.

---

## Deployment model

In production, a single Docker container runs both the backend and serves the frontend:

```
Docker container
├── uvicorn → FastAPI (port 8000)
│   ├── /api/*          → Python route handlers
│   ├── /webhook/meta   → Meta webhook
│   ├── /ws             → WebSocket
│   └── /{any}          → serves frontend/dist/ (SPA fallback)
└── frontend/dist/      → pre-built React assets (baked into image at build time)
```

An external PostgreSQL 17 database is required. The container itself is stateless.
