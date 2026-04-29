## Context

The system currently exposes booking functionality through a CLI (pydantic-ai conversational REPL) and a REST API. The frontend is entirely absent. This change adds two browser interfaces built as a single React + TypeScript + Vite project, a WebSocket-based chat backend, a JWT auth layer, and conversation persistence — all layered on top of the existing domain/service/DAO architecture without modifying it.

## Goals / Non-Goals

**Goals:**
- Customer chat UI (WebSocket, no auth, email identification, full booking agent)
- Admin dashboard SPA (React, JWT-protected, full CRUD for all entities + FullCalendar + chat history)
- Unified multi-channel conversation storage (web now, social media webhooks later)
- JWT OAuth2 auth for admin with role-based access (`admin` | `staff`)
- Orval-generated TypeScript client from FastAPI's OpenAPI schema
- Single Vite project, two HTML entry points (`chat`, `admin`), one build pipeline

**Non-Goals:**
- Social media platform webhook handlers (just the DB schema is multi-channel-ready)
- Customer login / accounts (customers are identified by email only)
- Real-time admin notifications (no SSE/WebSocket for admin)
- Email/SMS confirmation of bookings
- Payment integration

## Decisions

### D1: Single Vite project, two entry points, one `frontend/dist/` served by FastAPI

**Decision:** One Vite project at `frontend/` with `vite.config.ts` declaring two build inputs: `index.html` (admin) and `chat.html` (customer chat). FastAPI mounts `StaticFiles` at `/static` pointing to `frontend/dist/`. The admin SPA is served at `/admin` (redirects to `/static/index.html`); the chat UI is served at `/chat` (redirects to `/static/chat.html`).

**Rationale:** One `npm install`, one `npm run build`, one `orval` run. Shared Shadcn components, shared API client, shared TypeScript types. No monorepo complexity.

### D2: Shared booking agent instance, constructed once in FastAPI lifespan

**Decision:** The pydantic-ai `Agent` is constructed once in `create_app()` lifespan and stored on `app.state.agent`. WebSocket handlers and the REST chat endpoint retrieve it via `request.app.state.agent`. The CLI constructs its own agent instance separately (no shared state between processes).

**Rationale:** The agent object is stateless (no session data) and expensive to construct (loads model config). Per-request construction would be wasteful. Storing on `app.state` is the FastAPI-idiomatic approach for shared objects.

### D3: Per-conversation message history loaded from DB on each agent run

**Decision:** Each time a WebSocket message arrives, the handler loads the full conversation's message history from the `messages` table, converts them to `pydantic_ai.messages.ModelMessage` format, and passes them to `agent.run(..., message_history=history)`. The new messages from the result are persisted back immediately.

**Rationale:** This makes each WebSocket handler stateless — no in-memory session state to manage across reconnections. A customer can close the browser, reopen it, and resume the conversation from the DB. Social media webhooks use the same pattern.

**Trade-off:** For very long conversations (100+ messages) this adds a DB round-trip per message. Acceptable for a booking context; can be optimised with a cursor/cache later.

### D4: Conversation identity and customer resolution

**Decision:** The customer chat UI sends `POST /chat/conversations` with `{email, name, platform: "web"}` to create or resume a conversation. The API calls `CustomerService.get_or_create(email=...)` and returns a `{conversation_id, customer_id}`. Subsequent WebSocket connections authenticate with `?token={conversation_id}` (a UUID — not a security token, just a session key). The WebSocket endpoint validates the UUID exists in the DB.

**Rationale:** Customers don't have passwords. The conversation UUID is sufficient to resume a session. It is not a security boundary — it's a session identifier. No sensitive data is accessible via the WebSocket beyond the current customer's own conversation.

### D5: JWT auth for admin — access token (15 min) + refresh token (7 days)

**Decision:** `POST /auth/login` issues a short-lived JWT access token (15 min, in response body) and a long-lived refresh token (7 days, in `HttpOnly` cookie). `POST /auth/refresh` issues a new access token using the cookie refresh token. `POST /auth/logout` clears the cookie. All `/api/admin/*` routes require a valid `Authorization: Bearer <access_token>` header, enforced by a `get_current_user` FastAPI dependency.

**Rationale:** Short-lived access tokens limit exposure if leaked. `HttpOnly` cookie for refresh token prevents XSS access. This is the standard OAuth2 + JWT pattern. The admin frontend stores the access token in memory (React state), not `localStorage`, to prevent XSS theft.

### D6: User entity is separate from Employee — linked by optional FK

**Decision:** `User(id, email, password_hash, role, employee_id: nullable)` is a standalone entity in `domain/auth/`. An admin can create a `User` account and optionally link it to an existing `Employee`. This allows:
- A non-employee admin user (e.g., business owner who doesn't do treatments)
- An employee who has no login access
- An employee who does have login access (linked User)

**Rationale:** Not all employees need system access. Not all admin users are employees. The optional FK gives flexibility without forcing a 1:1 mapping.

### D7: Orval generates the TypeScript API client from FastAPI OpenAPI

**Decision:** FastAPI's `/openapi.json` endpoint feeds `orval.config.ts` at the root. Running `npm run orval` (or `make orval`) regenerates `frontend/src/api/generated/`. React Query hooks are generated alongside the raw fetch functions. Admin views import these hooks directly.

**Rationale:** Manual API client maintenance is error-prone. Orval ensures the TypeScript types always match the FastAPI schema. Tags on FastAPI routes (`tags=["employees"]`) control how Orval groups the generated hooks.

### D8: Admin route structure — `/api/admin/*` prefix for protected routes

**Decision:** All existing API routes remain unchanged (`/appointments`, `/employees`, etc.). A new `get_current_user` dependency is added to admin-only routes by including it in the router's default dependency list. The admin dashboard calls these same existing endpoints — no duplication of route logic. A separate `/api/admin/dashboard` endpoint provides aggregated stats (appointment count, customer count, etc.) for the admin home page.

**Rationale:** The existing REST API is already correct and tested. Protecting it with a JWT dependency is an additive change. Duplicating routes for admin would create two sources of truth.

### D9: Human-in-the-loop via conversation status + dedicated summarisation agent

**Decision:** Conversations have a `status` field (`active`, `pending_human`, `human_active`, `resolved`). Both the customer (via explicit request) and the agent (via an `escalate_to_human(reason)` tool) can trigger escalation. At escalation time, a **second dedicated LLM call** is made using a separate summarisation agent instance (stored on `app.state.summarisation_agent`) with a focused system prompt. It receives the full conversation history and returns a structured `HandoverSummary` Pydantic model with: `service_requested`, `bottleneck`, `current_ask`, and `full_summary_text`. This summary is stored as JSON text in `conversations.handover_summary` and surfaced to staff immediately when they open the queue item.

**Rationale for two-call approach:** Generating a structured summary inside the same agent run that is handling booking logic would mix concerns and make the booking system prompt more complex. A dedicated summarisation agent with its own focused prompt produces a cleaner, more reliable summary. Escalations are rare events, so the extra LLM call cost is negligible.

**Conversation status lifecycle:**
```
active ──► pending_human ──► human_active ──► active  (handed back to agent)
  │                               │
  └───────────────────────────► resolved
```

- `active` — agent handles all messages
- `pending_human` — escalated; agent sends holding message and stops responding; conversation appears in staff Live Queue
- `human_active` — staff member has claimed the conversation; staff messages delivered directly to customer WebSocket; agent does not respond
- `resolved` — conversation closed

**SSE for staff notifications:** When any conversation transitions to `pending_human`, the server pushes a `{ type: "escalation", conversation_id, customer_name, summary }` event to all authenticated staff members connected to `GET /admin/notifications`. Staff see a toast notification and the Live Queue badge updates.

**Staff reply mechanism:** `POST /chat/staff-message` (JWT-protected) accepts `{conversation_id, content}`, sets `status = human_active` if not already, persists the message with `role: staff`, and delivers it to the customer's active WebSocket connection. The customer sees staff messages identically to agent messages but with a different display name ("Support Team" vs "Assistant").

**Handback to agent:** `POST /chat/conversations/{id}/return-to-agent` (JWT-protected) sets `status = active`, persists a system message "You're now back with our booking assistant", and the next customer message is handled by the agent again (with the full conversation history including the staff exchange).

## Module layout

```
booking-agent/
├── frontend/                          NEW — Vite project
│   ├── index.html                     Admin SPA entry
│   ├── chat.html                      Customer chat entry
│   ├── vite.config.ts
│   ├── orval.config.ts
│   ├── tailwind.config.ts
│   ├── package.json
│   └── src/
│       ├── api/generated/             Orval output (gitignored)
│       ├── components/                Shared Shadcn components
│       ├── lib/                       Utilities (auth token, ws client)
│       └── pages/
│           ├── admin/
│           │   ├── App.tsx            Admin root + React Router
│           │   ├── layout/            Sidebar, header
│           │   ├── employees/         Employee list, form, service assignment
│           │   ├── services/          Service catalog CRUD
│           │   ├── customers/         Customer list + detail
│           │   ├── appointments/      FullCalendar view
│           │   ├── availability/      Availability rules management
│           │   └── chat-history/      TanStack Table of conversations
│           └── chat/
│               ├── App.tsx            Chat root
│               ├── EmailGate.tsx      First-load email prompt
│               ├── ConversationThread.tsx
│               └── ChatInput.tsx
│
└── src/booking_agent/
    ├── domain/
    │   ├── chat/                      NEW
    │   │   ├── models.py              Conversation, Message, Platform enum
    │   │   ├── dao.py                 ConversationDAO, MessageDAO
    │   │   └── service.py             ChatService
    │   └── auth/                      NEW
    │       ├── models.py              User, UserRole enum
    │       ├── dao.py                 UserDAO
    │       └── service.py             AuthService (login, token issuance)
    ├── infrastructure/
    │   └── orm.py                     MODIFIED — Conversation, Message, User ORM classes
    ├── api/
    │   ├── app.py                     MODIFIED — agent + summarisation_agent on app.state, chat/auth/HITL routers, SSE, StaticFiles
    │   ├── deps.py                    MODIFIED — get_current_user dependency
    │   ├── routes/
    │   │   ├── chat.py                NEW — POST /chat/conversations, POST /chat/message, POST /chat/staff-message, POST /chat/{id}/return-to-agent
    │   │   ├── auth.py                NEW — POST /auth/login, /refresh, /logout
    │   │   └── notifications.py       NEW — GET /admin/notifications (SSE)
    │   └── ws/
    │       ├── __init__.py
    │       └── chat.py                NEW — WebSocket /ws/chat/{conversation_id}
    └── agent.py                       MODIFIED — create_agent() and create_summarisation_agent() used by lifespan
```

## Database schema additions

The following ORM classes are added to `infrastructure/orm.py`, following the existing `BaseEntityMixin` and `Base` pattern. Alembic autogenerate produces the migrations from these definitions.

```python
# infrastructure/orm.py additions

class User(BaseEntityMixin, Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    email: Mapped[str] = mapped_column(sa.String, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(sa.String, nullable=False)
    role: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="staff")
    employee_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )


class Conversation(BaseEntityMixin, Base):
    __tablename__ = "conversations"
    __table_args__ = (
        # Deduplicate social media threads; web conversations have no external id
        sa.UniqueConstraint(
            "platform", "platform_conversation_id",
            name="uq_conversations_platform_external_id"
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id"), nullable=False
    )
    platform: Mapped[str] = mapped_column(
        sa.String, nullable=False, server_default="web"
    )
    platform_conversation_id: Mapped[str | None] = mapped_column(
        sa.String, nullable=True
    )
    status: Mapped[str] = mapped_column(
        sa.String, nullable=False, server_default="active"
    )
    handover_summary: Mapped[str | None] = mapped_column(
        sa.Text, nullable=True
    )


class Message(Base):
    """Messages are immutable — no updated_at, no BaseEntityMixin."""
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("conversations.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(sa.String, nullable=False)
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )
```

**Notes:**
- `platform`, `role`, and `status` columns are plain `VARCHAR` (not PostgreSQL enum types) — valid values are enforced at the application layer via Python enums. This avoids requiring a DB migration to add new platforms, roles, or statuses.
- `Message` does not use `BaseEntityMixin` — messages are immutable (no `updated_at`), and `created_at` is defined inline with `server_default=sa.func.now()`.
- `User.employee_id` uses `ondelete="SET NULL"` so deleting a user account does not cascade-delete the employee record.
- The `employees` table gains a nullable `user_id` FK (added in a separate Alembic migration step alongside the new tables).
- `Conversation.status` defaults to `"active"`. Valid values: `active`, `pending_human`, `human_active`, `resolved`.
- `Conversation.handover_summary` stores the JSON-serialised `HandoverSummary` as text; `None` until the first escalation.

## Risks / Trade-offs

- **Orval regeneration required after every API change** — mitigated by `make orval` in Makefile and CI
- **Long conversation history performance** — loading all messages per agent run is O(n). Acceptable for typical booking conversations (<30 messages). Add a limit/pagination later if needed.
- **Conversation UUID as session key is not a security boundary** — acceptable since the chat UI accesses only the customer's own conversation and no sensitive admin data
- **Frontend build as part of deployment** — `npm run build` must run before `uv run booking-agent serve`. Documented in Makefile and README.
- **`HttpOnly` cookie for refresh token requires same-origin or CORS config** — frontend and backend are same-origin (FastAPI serves the frontend), so no CORS issues.

## Open Questions

- Should the admin dashboard show a live chat view where staff can monitor/intervene in customer conversations? (Out of scope for now — the agent handles conversations autonomously.)
- Refresh token rotation (issue a new refresh token on each `/auth/refresh` call)? Adds security but complicates mobile/multi-tab use. Deferred.
