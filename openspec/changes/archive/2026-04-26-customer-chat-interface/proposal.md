## Why

Customers currently have no self-service way to interact with the business — all bookings go through the owner's CLI or a technical REST client. This change adds two browser interfaces: a customer-facing chat UI where customers book appointments conversationally via the existing pydantic-ai agent, and an admin dashboard where business staff manage employees, services, customers, appointments, and chat history. Both are built as a single React + TypeScript + Vite project with two entry points, served as static files from FastAPI. Conversation storage is designed as a unified multi-channel model from the start so social media platform integrations (WhatsApp, Instagram, Telegram) can write into the same tables later via webhooks.

## What Changes

- Add `conversations` and `messages` tables with `platform` enum (`web`, `whatsapp`, `instagram`, `telegram`) and `platform_conversation_id` for future external correlation
- Add a WebSocket endpoint (`/ws/chat/{conversation_id}`) that runs the booking agent and streams responses in real time
- Add a REST fallback endpoint (`POST /chat/message`) for webhook-based social media integrations
- Add a `User` entity with hashed password and role (`admin` | `staff`) for admin dashboard auth; employees gain an optional `user_id` FK
- Add OAuth2 password flow + JWT access/refresh token auth, protecting all admin API endpoints
- Add human-in-the-loop (HITL) support: customers or the agent can escalate a conversation to a staff member; at escalation time, a second LLM call generates a structured handover summary (bottleneck + current ask) stored on the conversation; staff are notified via SSE and can take over, reply directly, and hand back to the agent
- Add a React + TypeScript + Vite frontend (`frontend/`) with two entry points: `chat` (customer-facing) and `admin` (staff-facing)
- Chat UI: WebSocket-powered conversation thread, customer identified by email, Shadcn components
- Admin dashboard: employees, services, customers, appointments (FullCalendar), availability rules, chat history (TanStack Table)
- FastAPI serves the built frontend as static files; Orval auto-generates the TypeScript API client from the OpenAPI schema

## Capabilities

### New Capabilities
- `chat-messaging`: `Conversation` and `Message` domain models, DAOs, and service layer. Multi-channel schema with `platform` enum and `platform_conversation_id`. Messages store `role` (`customer` | `assistant`), `content`, and `timestamp`.
- `chat-websocket-api`: WebSocket endpoint at `/ws/chat/{conversation_id}`. Accepts customer messages, runs the booking agent with per-conversation history loaded from DB, streams the agent text response back, and persists both inbound and outbound messages.
- `chat-rest-api`: `POST /chat/message` synchronous REST endpoint for webhook-based integrations. Same agent invocation and persistence logic as the WebSocket path, returning the agent response in the HTTP response body.
- `user-auth`: `User` entity (email, hashed password, role: `admin` | `staff`). OAuth2 password flow with JWT access tokens and refresh tokens. `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`. FastAPI dependency that validates JWT on protected routes. Employees gain an optional nullable `user_id` FK.
- `admin-dashboard`: React 18 + TypeScript + Vite SPA (`frontend/`) with Tailwind CSS + Shadcn UI. Admin entry point covers: employees (with service assignments), services, customers, appointments (FullCalendar), availability rules, and chat history (TanStack Table). Orval generates the TypeScript API client from the FastAPI OpenAPI schema. React Query manages server state.
- `chat-hitl`: Human-in-the-loop escalation. `ConversationStatus` enum (`active`, `pending_human`, `human_active`, `resolved`) on the `Conversation` model. An `escalate_to_human(reason)` agent tool sets the status, generates a `HandoverSummary` via a second dedicated LLM call (service requested, bottleneck, current ask, full summary text), and stores it on the conversation. SSE endpoint (`GET /admin/notifications`) pushes escalation events to authenticated staff. `POST /chat/staff-message` lets staff reply directly into the customer's WebSocket stream. `POST /chat/conversations/{id}/return-to-agent` hands the conversation back to the agent.
- `customer-chat-ui`: Customer-facing chat entry point within the same Vite project. WebSocket-powered conversation thread. Customer identifies by email on first load; conversation is created or resumed. Shadcn message bubbles and input. No auth required.

### Modified Capabilities
- `http-api`: FastAPI app gains WebSocket router, auth router, SSE notification endpoint, admin API route protection via JWT dependency, and static file serving for the built frontend. `create_app()` lifespan constructs a shared booking agent instance and a shared summarisation agent instance reused across WebSocket sessions.
- `data-persistence`: New tables: `conversations`, `messages`, `users`. `conversations` gains `status` and `handover_summary` columns. `employees` table gains nullable `user_id` FK. Alembic migrations required.
- `chat-messaging`: `Conversation` gains `status: ConversationStatus` and `handover_summary: str | None`. `MessageRole` gains `staff` value.

## Impact

- **New dependencies (Python)**: `bcrypt>=4.0.0` for password hashing (used directly, not via passlib), `PyJWT>=2.8.0` for JWT token issuance and verification
- **New dependencies (frontend)**: `react`, `react-dom`, `@tanstack/react-query`, `@fullcalendar/react`, `@tanstack/react-table`, `shadcn/ui`, `tailwindcss`, `vite`, `orval`, TypeScript
- **New directory**: `frontend/` at project root (Vite project with `src/pages/chat/` and `src/pages/admin/`)
- **New domain package**: `domain/chat/` (models, dao, service), `domain/auth/` (models, dao, service)
- **New API files**: `api/routes/chat.py`, `api/routes/auth.py`, `api/ws/chat.py`
- **Build step**: `npm run build` in `frontend/` outputs to `frontend/dist/` served by FastAPI via `StaticFiles`
- **Makefile**: new `make frontend-build`, `make frontend-dev`, `make orval` targets
- **No changes** to existing domain packages, DAOs, or services
