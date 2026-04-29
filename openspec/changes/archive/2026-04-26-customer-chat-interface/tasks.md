## 1. Python Dependencies

- [x] 1.1 Add `bcrypt>=4.0.0` and `PyJWT>=2.8.0` to `[project.dependencies]` in `pyproject.toml` (replaces passlib and python-jose)
- [x] 1.2 Run `uv sync --group dev` and confirm lockfile updates
- [x] 1.3 Add `auth` nested settings section to `settings.py`: `secret_key: str`, `algorithm: str = "HS256"`, `access_token_expire_minutes: int = 15`, `refresh_token_expire_days: int = 7`
- [x] 1.4 Add `BOOKING_AGENT__AUTH__SECRET_KEY` to `.env.example`

## 2. Database & ORM

- [x] 2.1 Add `Conversation` ORM class to `infrastructure/orm.py` using `BaseEntityMixin`: `id`, `customer_id` (FK → customers), `platform` (String NOT NULL), `platform_conversation_id` (String nullable), UNIQUE constraint on `(platform, platform_conversation_id)` where not null
- [x] 2.2 Add `Message` ORM class (no `BaseEntityMixin`): `id`, `conversation_id` (FK → conversations), `role` (String NOT NULL), `content` (Text NOT NULL), `created_at` (server_default=now())
- [x] 2.3 Add `User` ORM class using `BaseEntityMixin`: `id`, `email` (unique NOT NULL), `password_hash` (NOT NULL), `role` (String NOT NULL, default `"staff"`), `employee_id` (FK → employees nullable)
- [x] 2.4 Add nullable `user_id` column (FK → users, SET NULL on delete) to `Employee` ORM class
- [x] 2.5 Generate Alembic migration: `make db-migrate MSG="add conversations messages users"`
- [x] 2.6 Apply migration: `make db-upgrade` and verify all new tables and columns exist

## 3. Chat Domain — Models, DAOs, Service

- [x] 3.1 Create `domain/chat/__init__.py`
- [x] 3.2 Create `domain/chat/models.py`: `Platform` str enum (`web`, `whatsapp`, `instagram`, `telegram`), `MessageRole` str enum (`customer`, `assistant`), `Conversation(BaseModel)` with `new()` + `to_orm()`, `Message(BaseModel)` with `new()` + `to_orm()`
- [x] 3.3 Create `domain/chat/dao.py`: `ConversationDAO(@dataclass, session)` with `create`, `get_by_id`, `get_by_platform(platform, platform_conversation_id)`, `list_by_customer`; `MessageDAO(@dataclass, session)` with `create`, `list_by_conversation` (ordered by created_at)
- [x] 3.4 Create `domain/chat/service.py`: `ChatService(@dataclass, session)` with `_conv_dao` and `_msg_dao` in `__post_init__`; methods: `get_or_create_conversation`, `add_message`, `get_history`, `get_conversation`; helper `messages_to_pydantic_ai(messages) -> list[ModelMessage]`

## 4. Auth Domain — Models, DAO, Service

- [x] 4.1 Create `domain/auth/__init__.py`
- [x] 4.2 Create `domain/auth/models.py`: `UserRole` str enum (`admin`, `staff`), `User(BaseModel)` with `new()` + `to_orm()`
- [x] 4.3 Create `domain/auth/dao.py`: `UserDAO(@dataclass, session)` with `create`, `get_by_id`, `get_by_email`, `list_all`, `update`, `delete`
- [x] 4.4 Create `domain/auth/service.py`: `hash_password(plain) -> str`, `verify_password(plain, hashed) -> bool` using `passlib`; `AuthService(@dataclass, session)` with `_dao` in `__post_init__`; methods: `authenticate(email, password) -> User`, `create_access_token(user) -> str`, `create_refresh_token(user) -> str`, `verify_access_token(token) -> User`

## 5. API — Auth Endpoints & Dependencies

- [x] 5.1 Add `get_chat_service`, `get_auth_service` dependency functions to `api/deps.py`
- [x] 5.2 Add `get_current_user` dependency to `api/deps.py`: reads `Authorization: Bearer` header, calls `AuthService.verify_access_token()`, returns `User`; raises 401 if missing/invalid
- [x] 5.3 Add `require_admin` dependency to `api/deps.py`: wraps `get_current_user`, raises 403 if `user.role != UserRole.ADMIN`
- [x] 5.4 Create `api/routes/auth.py`: `POST /auth/login` (issues access token in body + refresh token HttpOnly cookie), `POST /auth/refresh` (reads cookie, issues new access token), `POST /auth/logout` (clears cookie, 204)
- [x] 5.5 Create `api/models/auth.py`: `LoginRequest`, `TokenOut`, `UserOut` DTOs

## 6. API — Chat REST Endpoints

- [x] 6.1 Create `api/models/chat.py`: `ConversationCreateRequest`, `ConversationOut`, `MessageOut`, `ChatMessageRequest`, `ChatMessageResponse` DTOs
- [x] 6.2 Create `api/routes/chat.py`: `POST /chat/conversations` (get_or_create), `POST /chat/message` (sync agent invocation), `GET /chat/conversations/{id}/messages` (history)

## 7. API — WebSocket Chat Handler

- [x] 7.1 Create `api/ws/__init__.py`
- [x] 7.2 Create `api/ws/chat.py`: WebSocket route at `/ws/chat/{conversation_id}`; validate conversation exists (close 4004 if not); receive loop: persist customer message → load history → run `app.state.agent` → persist assistant message → send response; catch agent exceptions and send error message without disconnecting

## 8. App Factory Updates

- [x] 8.1 Update `api/app.py` lifespan to construct and store `create_agent(...)` on `app.state.agent`
- [x] 8.2 Register `auth.router`, `chat.router`, and WebSocket router in `create_app()`
- [x] 8.3 Mount `StaticFiles(directory="frontend/dist", html=True)` at `/static` in `create_app()` (with a guard for directory existence so tests don't fail if not built)
- [x] 8.4 Add `/chat` and `/admin` redirect routes in `create_app()`

## 9. Makefile Updates

- [x] 9.1 Add `frontend-install` target: `npm install` in `frontend/`
- [x] 9.2 Add `frontend-dev` target: `npm run dev` in `frontend/`
- [x] 9.3 Add `frontend-build` target: `npm run build` in `frontend/`
- [x] 9.4 Add `orval` target: `npm run orval` in `frontend/`

## 10. Frontend — Vite Project Scaffold

- [x] 10.1 Initialise `frontend/` with `npm create vite@latest . -- --template react-ts`
- [x] 10.2 Install dependencies: `tailwindcss`, `@shadcn/ui`, `@tanstack/react-query`, `@tanstack/react-table`, `@fullcalendar/react`, `@fullcalendar/daygrid`, `@fullcalendar/timegrid`, `@fullcalendar/interaction`, `react-router-dom`, `orval` (dev), `axios`
- [x] 10.3 Configure Tailwind CSS (`tailwind.config.ts`, `postcss.config.js`, import in `index.css`)
- [x] 10.4 Initialise Shadcn UI: `npx shadcn@latest init`
- [x] 10.5 Configure Vite multi-entry in `vite.config.ts`: inputs `index.html` (admin) and `chat.html` (customer chat)
- [x] 10.6 Create `orval.config.ts` pointing to `http://localhost:8000/openapi.json`, output to `src/api/generated/`
- [x] 10.7 Add `orval` script to `package.json`
- [x] 10.8 Run `make orval` (with the server running) and verify `src/api/generated/` is populated

## 11. Frontend — Shared Infrastructure

- [x] 11.1 Create `src/lib/axios.ts`: Axios instance with base URL, request interceptor that adds `Authorization: Bearer` header from React context
- [x] 11.2 Create `src/lib/auth.ts`: React context and hook `useAuth()` for storing/clearing access token in memory
- [x] 11.3 Create `src/lib/queryClient.ts`: React Query client with global 401 error handler that redirects to `/admin/login`
- [x] 11.4 Install Shadcn components: `button`, `input`, `card`, `dialog`, `sheet`, `dropdown-menu`, `table`, `badge`, `avatar`, `sidebar`, `toast`

## 12. Frontend — Admin App

- [x] 12.1 Create `index.html` admin entry point and `src/pages/admin/App.tsx` with React Router routes
- [x] 12.2 Create `src/pages/admin/layout/AdminLayout.tsx`: sidebar (Shadcn Sidebar), top header with user name + logout
- [x] 12.3 Create `src/pages/admin/auth/LoginPage.tsx`: email + password form, calls `POST /auth/login`, stores token via `useAuth()`
- [x] 12.4 Create `ProtectedRoute.tsx` component: redirects to `/admin/login` if no token
- [x] 12.5 Create `src/pages/admin/employees/EmployeesPage.tsx`: TanStack Table with columns (name, email, phone, is_active, service badges), inline deactivate/reactivate, Sheet for create/edit, service assignment multi-select
- [x] 12.6 Create `src/pages/admin/services/ServicesPage.tsx`: TanStack Table, Dialog for create/edit/delete
- [x] 12.7 Create `src/pages/admin/customers/CustomersPage.tsx`: TanStack Table with active/inactive toggle, link to conversation history
- [x] 12.8 Create `src/pages/admin/appointments/AppointmentsPage.tsx`: FullCalendar with month/week/day views; event click opens appointment detail Sheet with cancel action; empty slot click and "New Appointment" button both open the phone-in booking form
- [x] 12.8a Create `src/pages/admin/appointments/PhoneInBookingForm.tsx`: customer search/create inline (by name or email), service selector, employee selector (filtered to capable employees), date + time pickers, optional title override; submits to `POST /appointments` or smart booking endpoint; displays conflict error inline without closing the form
- [x] 12.9 Create `src/pages/admin/availability/AvailabilityPage.tsx`: rules grouped by employee + global, add/delete rule form per group
- [x] 12.10 Create `src/pages/admin/chat-history/ChatHistoryPage.tsx`: TanStack Table of conversations (customer, platform, date, message count); row click opens read-only message thread panel

## 13. Frontend — Customer Chat App

- [x] 13.1 Create `chat.html` chat entry point and `src/pages/chat/App.tsx`
- [x] 13.2 Create `src/pages/chat/EmailGate.tsx`: Shadcn Card with name + email form; on submit calls `POST /chat/conversations`; stores `conversation_id` in `sessionStorage`; on mount checks `sessionStorage` to skip gate if already set
- [x] 13.3 Create `src/pages/chat/ConversationThread.tsx`: scrollable message list, `MessageBubble` component (right-aligned for customer, left-aligned for assistant), typing indicator (animated dots)
- [x] 13.4 Create `src/pages/chat/ChatInput.tsx`: pinned-bottom input with send button; on submit sends over WebSocket and triggers optimistic message render
- [x] 13.5 Create `src/lib/useWebSocket.ts`: hook that manages WebSocket lifecycle (connect on mount, reconnect on disconnect, send/receive messages), exposes `sendMessage(content)` and `messages` state
- [x] 13.6 Verify mobile-responsive layout (320px viewport): thread scrolls independently, input stays pinned at bottom

## 14. Human-in-the-Loop (HITL)

- [x] 14.1 Add `ConversationStatus` enum (`active`, `pending_human`, `human_active`, `resolved`) to `domain/chat/models.py`
- [x] 14.2 Add `HandoverSummary(BaseModel)` to `domain/chat/models.py` with fields: `service_requested`, `bottleneck`, `current_ask`, `full_summary_text`
- [x] 14.3 Add `staff` value to `MessageRole` enum in `domain/chat/models.py`
- [x] 14.4 Add `status: ConversationStatus` (default `active`) and `handover_summary: str | None` fields to `Conversation` domain model and ORM class
- [x] 14.5 Add `update_status`, `set_handover_summary`, `list_by_status` methods to `ConversationDAO`
- [x] 14.6 Add `update_status`, `set_handover_summary`, `list_pending` methods to `ChatService`
- [x] 14.7 Add `create_summarisation_agent() -> Agent[None, HandoverSummary]` to `agent.py` with focused summarisation system prompt and `result_type=HandoverSummary`
- [x] 14.8 Store `summarisation_agent` on `app.state` in `create_app()` lifespan alongside the booking agent
- [x] 14.9 Implement `escalate_to_human(ctx, reason)` tool in `agent.py`: load history → format transcript → run summarisation agent → store summary → update status → broadcast SSE → return holding message
- [x] 14.10 Register `escalate_to_human` tool on the booking agent and update system prompt to instruct when to call it
- [x] 14.11 Add `app.state.active_connections: dict[str, WebSocket]` registry; update WebSocket handler to register on accept and deregister on disconnect
- [x] 14.12 Update WebSocket handler to check `conversation.status` before agent invocation: `pending_human` → holding message, `human_active` → staff-handling message, `resolved` → close 4000
- [x] 14.13 Implement SSE broadcast mechanism: `app.state.sse_queues: list[asyncio.Queue]`; add/remove queues on staff connect/disconnect; push events from `escalate_to_human` tool
- [x] 14.14 Create `api/routes/notifications.py`: `GET /admin/notifications` SSE endpoint (JWT-protected); subscribes to `app.state.sse_queues`; sends `escalation`, `resolved`, and `ping` events
- [x] 14.15 Add `POST /chat/staff-message` to `api/routes/chat.py` (JWT-protected): validate conversation, set `human_active`, persist staff message, deliver to `active_connections`
- [x] 14.16 Add `POST /chat/conversations/{id}/return-to-agent` to `api/routes/chat.py` (JWT-protected): set `active`, persist handback system message
- [x] 14.17 Register `notifications.router` in `create_app()`
- [x] 14.18 Alembic migration: add `status` (VARCHAR, DEFAULT `active`) and `handover_summary` (TEXT, nullable) columns to `conversations` table

## 15. Frontend — Live Queue & HITL

- [x] 15.1 Create `src/lib/useSSE.ts`: hook that connects to `GET /admin/notifications`, parses events, exposes `escalations` and `onEscalation(cb)` interface; reconnects on disconnect
- [x] 15.2 Update `AdminLayout.tsx`: subscribe to SSE on mount; show Live Queue badge with pending conversation count; display toast on `escalation` event
- [x] 15.3 Create `src/pages/admin/live-queue/LiveQueuePage.tsx`: list of `pending_human` + `human_active` conversation cards; each card shows bottleneck (highlighted), current ask, customer name, time waiting, "Take over" + "View history" actions
- [x] 15.4 Create `src/pages/admin/live-queue/TakeoverPanel.tsx`: split panel — left scrollable thread (customer/assistant/staff messages styled distinctly), right reply box with send button + "Return to agent" button
- [x] 15.5 Update `ChatHistoryPage.tsx`: add `status` badge column; style staff messages in read-only thread panel

## 16. Tests

- [x] 16.1 Create `tests/test_chat_dao.py`: `ConversationDAO` (create, get_by_id, get_by_platform, update_status, list_by_status) and `MessageDAO` (create, list_by_conversation ordering)
- [x] 16.2 Create `tests/test_chat_service.py`: `ChatService` (get_or_create_conversation, add_message, get_history, update_status, list_pending, messages_to_pydantic_ai — staff messages excluded)
- [x] 16.3 Create `tests/test_auth_service.py`: `hash_password`/`verify_password`, `AuthService.authenticate`, `create_access_token`/`verify_access_token`, expired token rejection
- [x] 16.4 Create `tests/integration/test_auth_api.py`: login/refresh/logout endpoints
- [x] 16.5 Create `tests/integration/test_chat_api.py`: `POST /chat/conversations`, `POST /chat/message`, `GET /chat/conversations/{id}/messages`, `POST /chat/staff-message` (valid + 404), `POST /chat/{id}/return-to-agent`
- [x] 16.6 Update `tests/conftest.py`: add `chat_svc`, `auth_svc` fixtures; TRUNCATE includes `conversations`, `messages`, `users`
- [x] 16.7 Run `make test` and confirm all tests pass

## 17. Final Verification

- [x] 17.1 Run `make frontend-build` and verify `frontend/dist/` is populated
- [x] 17.2 Start `make serve`; verify `/chat` serves customer chat UI and `/admin` serves admin login
- [x] 17.3 Smoke test: open `/chat`, enter email, send booking query, verify agent responds and message persists in DB
- [x] 17.4 Smoke test: type "speak to a human" in chat, verify conversation status → `pending_human`, handover summary generated, SSE event fires
- [x] 17.5 Smoke test: open `/admin` → Live Queue, see escalation card with bottleneck + current ask, take over, reply, verify customer sees staff message in real time
- [x] 17.6 Smoke test: click "Return to agent", send another message, verify agent resumes
- [x] 17.7 Smoke test: phone-in booking form — create appointment for new customer, verify calendar event appears
- [x] 17.8 Add `create_admin_user` seed helper or CLI command for bootstrapping the first admin user
