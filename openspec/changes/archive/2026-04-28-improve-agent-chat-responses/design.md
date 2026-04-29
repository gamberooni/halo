## Context

The booking agent is a pydantic-ai `Agent` used across three surfaces: a CLI REPL (`cli/main.py`), a WebSocket handler (`api/ws/chat.py`), and an HTTP endpoint (`api/routes/chat.py`). Several issues combine to produce a broken and confusing customer experience:

- Tool return strings contain truncated UUIDs (`id[:8]...`) that are both shown to customers and useless for subsequent tool calls — the ID round-trip is broken
- The system prompt has no knowledge of today's date or the shop's timezone, so the LLM asks customers for both
- Employees with no schedule for a given day fall through to global availability rules and appear available when they are not
- The WebSocket handler blocks until the full LLM response is assembled before sending anything — no streaming
- `messages_to_pydantic_ai` reconstructs history as plain text turns only, stripping all tool call/return context from multi-turn conversations
- Customer messages sent while a conversation is `pending_human` are silently discarded
- The `active_connections` dict is read with `getattr(state, "active_connections", {})` — if the key doesn't exist, a throwaway dict is returned and writes to it are lost, so staff push messages never reach live customers
- The HTTP `POST /chat/message` endpoint does not detect `ESCALATE_TO_HUMAN:` and returns the raw sentinel string to the caller
- The CLI REPL holds one DB session open for the entire process lifetime, accumulating stale ORM identity-map state

This is a cross-cutting change touching `agent.py`, `deps.py`, three domain modules (`services/dao.py`, `availability/service.py`, `chat/service.py`), two API layers (`ws/chat.py`, `routes/chat.py`), and the CLI.

## Goals / Non-Goals

**Goals:**
- Fix the broken ID round-trip so `_list_services` / `_list_appointments` produce IDs the LLM can actually use in `_smart_book` and `_cancel_appointment`
- Remove all UUID leakage from customer-facing tool output
- Give the LLM the context it needs (today's date, timezone, shop name) at construction time so it stops asking customers for them
- Add fuzzy service name search so customers can use natural language instead of exact names
- Fix the availability fallback bug so unscheduled employees are not shown as available
- Fix the `messages_to_pydantic_ai` history reconstruction to avoid LLM context corruption
- Add WebSocket streaming so customers see tokens incrementally
- Fix `active_connections` write so staff messages reach live customers
- Persist customer messages in `pending_human` state for complete staff handover history
- Add message length capping and per-connection rate limiting to the WebSocket
- Fix the HTTP escalation sentinel detection
- Fix the CLI session lifecycle

**Non-Goals:**
- DB schema changes — all fixes are in application logic only
- New third-party dependencies — fuzzy search uses SQL `ILIKE`, rate limiting uses an in-process counter
- WebSocket auth / JWT validation — existing auth model unchanged
- Admin tool separation (creating employees/services via a separate admin agent) — left for a future change
- Sliding window or summarisation of long conversation history — unbounded history is a known limitation tracked separately

## Decisions

### Decision 1: ID exposure — structured data section in tool return strings

**Problem:** Tool return strings serve two audiences simultaneously: the LLM (needs full IDs for chaining) and the customer (must never see UUIDs). Today both are in the same human-readable string.

**Decision:** Tool functions return a two-part string format:

```
<human-readable display text>

[INTERNAL DATA — do not show to customer]
service_id: <full-uuid>
employee_id: <full-uuid>
```

The system prompt instructs the agent that any content after the `[INTERNAL DATA]` marker is for its own use only and must never be relayed to customers. This is a prompt-engineering contract rather than a structural API.

**Alternatives considered:**
- Return a structured dict/object from tools and let pydantic-ai serialise it — rejected because pydantic-ai tool functions must return `str` for text agents; returning non-string types would require a custom output type and changes the agent's output contract.
- Use a separate "lookup" tool the LLM calls to get IDs — rejected because it adds an extra LLM round-trip for every booking flow and makes the conversation feel slower.
- Store IDs in a side-channel dict on `BookingDeps` — rejected because it introduces mutable shared state and complicates the tool function contract.

---

### Decision 2: `create_agent()` signature — inject context at construction time

**Problem:** The system prompt is a static string constant. Shop name, today's date, and timezone need to be dynamic.

**Decision:** `create_agent()` accepts `shop_name: str`, `today_date: str`, `timezone: str`, and `dry_run: bool = False`. The `SYSTEM_INSTRUCTIONS` constant becomes an f-string template interpolated at call time. Call sites (`cli/main.py`, `api/app.py`) are updated to pass these values. `today_date` is formatted at call time as `datetime.now(tz).strftime("%A, %B %d, %Y")`.

**Alternatives considered:**
- Use pydantic-ai's dynamic instructions (a callable that receives `RunContext`) — this would allow per-turn date injection but adds complexity and the date changes at most once per day, so construction-time injection is sufficient.
- Inject via `BookingDeps` and reference in a dynamic system prompt callable — feasible but heavier; the date and shop name are constants for the lifetime of a server process.

---

### Decision 3: Fuzzy service search — `ILIKE` in `ServiceDAO`, new `_search_service` tool

**Problem:** The LLM must know the exact service UUID to call `_find_available_employees` or `_smart_book`. The only way to get it is `_list_services`, but customers say "facial" not "Classic Facial".

**Decision:** Add `ServiceDAO.search_by_name(query: str) -> list[Service]` using `WHERE name ILIKE '%query%' AND is_active = true ORDER BY name`. Register a new `_search_service(name: str)` tool on the agent. The system prompt instructs the agent to call `_search_service` when a customer mentions a service by informal name. The tool returns both display text and the `[INTERNAL DATA]` block with full service IDs.

**Alternatives considered:**
- PostgreSQL `pg_trgm` trigram similarity — better fuzzy matching but requires a DB extension and migration; `ILIKE` is sufficient for a service catalog of under 100 items.
- Embed service names in the system prompt at construction time — avoids an extra tool call but becomes stale if services are added; a tool call is always fresh.

---

### Decision 4: Availability fallback — remove global fallback for employee-specific queries

**Problem:** `AvailabilityService.check_slots(date, employee_id)` falls back to global rules when the employee has no rules for that day, incorrectly marking them as available.

**Decision:** When `employee_id` is provided and `get_employee_rules(employee_id, day)` returns an empty list, `check_slots` returns `[]` immediately without falling back. Global rules are only consulted when `employee_id is None`.

**Alternatives considered:**
- Add a separate `is_scheduled_today` flag to the employee model — over-engineering; the rule list absence already encodes "not scheduled".
- Keep fallback but filter by service_ids — the junction table `availability_rule_services` already exists but is not used for filtering in the current slot computation; fixing the fallback correctly is simpler.

---

### Decision 5: Message history reconstruction — best-effort tool part preservation

**Problem:** `messages_to_pydantic_ai` strips tool call/return pairs, giving the LLM an invalid message sequence for multi-turn flows.

**Decision:** The stored `Message.content` for assistant messages is plain text (the final response). Tool call/return pairs from intermediate LLM steps are not stored in the DB. Therefore true round-trip preservation is not possible from DB records alone.

The fix is to keep the valid alternating `ModelRequest` / `ModelResponse` sequence but ensure the sequence is structurally correct: skip any consecutive same-role messages to prevent pydantic-ai validation errors. The system prompt context (date, shop name) provides enough grounding for the LLM to function correctly even without tool replay in history.

Full tool-part persistence (storing intermediate tool call JSON in the DB) is a larger change tracked separately.

**Alternatives considered:**
- Store pydantic-ai `ModelMessage` JSON blobs in the DB alongside the `content` text — correct but requires a schema migration, a new `Message` field, and serialisation/deserialisation logic; deferred to a future change.
- Use pydantic-ai's in-memory history only, reconstruct from DB on reconnect — already the current approach; the reconstruction is what needs to be fixed.

---

### Decision 6: WebSocket streaming — `agent.run_stream()` with delta frames

**Problem:** The WS handler blocks until the full response is ready, giving customers no feedback while the LLM thinks.

**Decision:** Replace `result = await agent.run(...)` with `async with agent.run_stream(...) as streamed:` followed by iteration over `streamed.stream_text(delta=True)`. Each delta is sent as `{"type": "delta", "content": chunk}`. The full text is assembled and persisted at the end. A `{"type": "done"}` frame is always sent in a `finally` block.

Frame schema:
```json
{"type": "delta", "content": "<token chunk>"}  // zero or more
{"type": "error", "content": "<message>"}       // on exception, before done
{"type": "done"}                                // always last
```

**Alternatives considered:**
- Server-Sent Events (SSE) instead of WebSocket — the WS connection is already established for bidirectional chat; adding SSE alongside it adds surface area.
- pydantic-ai `event_stream_handler` — provides fine-grained events (tool calls etc.) but is heavier than needed; `stream_text(delta=True)` gives exactly what the frontend needs.

---

### Decision 7: `active_connections` — direct attribute access, not `getattr` default

**Problem:** `getattr(websocket.app.state, "active_connections", {})` returns a throwaway empty dict when the attribute doesn't exist, so writes are lost.

**Decision:** Access `websocket.app.state.active_connections` directly (no `getattr`). `create_app()` lifespan already initialises `app.state.active_connections = {}` on startup, so the attribute always exists in production. In tests that bypass lifespan, test fixtures must set this attribute explicitly.

---

### Decision 8: PENDING_HUMAN message persistence — persist before sending hold message

**Problem:** Customer messages during `pending_human` status are not stored in the DB, so staff see an incomplete handover history.

**Decision:** Before sending the holding message, always call `chat_svc.add_message(role=CUSTOMER, content=data)`. The same applies to `human_active` — persist then send the informational reply. This ensures staff always see the full uninterrupted message thread.

---

### Decision 9: Rate limiting — in-process per-connection counter

**Problem:** No guard against burst LLM calls from a single WebSocket connection.

**Decision:** A simple in-process counter per connection: `calls_this_minute: int` and `window_start: float`. If `calls_this_minute >= MAX_CALLS_PER_MINUTE` (default 20), reject the message with `{"type": "error", "content": "Too many messages. Please wait a moment."}` without invoking the LLM. The counter resets when `time.monotonic() - window_start > 60`.

Message length cap: if `len(data) > MAX_MESSAGE_BYTES` (default 4096), reject with an error frame.

**Alternatives considered:**
- Redis-backed rate limiting — required for multi-process deployments but adds a dependency; a single-process in-memory counter is sufficient for the current single-uvicorn-worker deployment.
- FastAPI `slowapi` middleware — applies globally, not per-connection; per-connection is the right granularity for WebSocket.

---

### Decision 10: HTTP escalation — reuse `_handle_escalation` from the WS handler

**Problem:** The HTTP `send_message` endpoint in `routes/chat.py` returns the raw sentinel string to callers.

**Decision:** Extract `_handle_escalation` from `ws/chat.py` into a shared module (e.g. `api/_escalation.py`) and call it from both the HTTP route and the WS handler. The HTTP route replaces the sentinel response with the same customer-friendly holding message the WS handler uses.

---

### Decision 11: CLI session lifecycle — session per turn via helper

**Problem:** `_run_repl` wraps the entire loop in one `async with db.session()`.

**Decision:** Move the `async with db.session()` block inside `_run_repl`'s loop body. Service objects are re-instantiated each turn (they are stateless wrappers around a session). History (`list[ModelMessage]`) is maintained as a local variable in the loop and passed across turns as before — it is not session-dependent.

## Risks / Trade-offs

**[Risk] `[INTERNAL DATA]` prompt contract relies on LLM compliance → Mitigation:** The system prompt uses strong normative language ("never show content after this marker to the customer"). This is a soft contract enforced by the model, not by code. If the model ignores it, UUIDs could still appear. A future hardening pass could switch to a structured tool return type, but the current pydantic-ai `str` return constraint makes this non-trivial.

**[Risk] `ILIKE` fuzzy search may return too many or too few results → Mitigation:** For a spa service catalog of ~10–20 items, `ILIKE '%query%'` is sufficient. If the catalog grows significantly, a ranked trigram approach can replace it with no spec changes.

**[Risk] Streaming WS frames may arrive out of order on slow connections → Mitigation:** WebSocket messages are ordered by the protocol; ordering is guaranteed within a single connection.

**[Risk] In-process rate limiter is per-worker, not global → Mitigation:** Current deployment is single-worker uvicorn. Documented as a known limitation; Redis-backed limiter is the upgrade path for multi-worker deployments.

**[Risk] Tool message part loss in history reconstruction persists → Mitigation:** The structural validity fix (no consecutive same-role messages) prevents pydantic-ai errors. The LLM will still lack intermediate tool context for resumed sessions, but this is an improvement over the current state and full persistence is tracked as a follow-up.

**[Risk] CLI session-per-turn increases DB connection overhead → Mitigation:** The connection pool (`AsyncAdaptedQueuePool`) amortises connection acquisition cost. The CLI is single-user, so this has negligible impact.

## Migration Plan

1. All changes are backward-compatible at the API level — no request/response schema changes, no DB migrations.
2. `create_agent()` signature change: all three call sites (`cli/main.py`, `api/app.py`, tests) must be updated to pass `shop_name`, `today_date`, `timezone`. The call in `api/app.py` reads these from `settings` at startup.
3. WebSocket frame schema change: the frontend currently expects `{"role": "assistant", "content": "..."}`. The new schema uses `{"type": "delta", "content": "..."}` and `{"type": "done"}`. The frontend customer chat UI must be updated to handle the new frame types before the backend is deployed. Deploy order: frontend first, then backend.
4. No rollback complexity — all changes are isolated to application code.

## Open Questions

- ~~**Shop name source:** Should `shop_name` come from a new `settings.shop_name` field (with a default), or be hard-coded at the call site as `"Glow Spa"` for now?~~ **Resolved:** `settings.shop_name: str = "Glow Spa"` (`BOOKING_AGENT__SHOP_NAME`).
- ~~**MAX_CALLS_PER_MINUTE and MAX_MESSAGE_BYTES:** Should these be settings fields or module-level constants?~~ **Resolved:** `settings.ws_max_calls_per_minute: int = 20` and `settings.ws_max_message_bytes: int = 4096` (`BOOKING_AGENT__WS_MAX_CALLS_PER_MINUTE`, `BOOKING_AGENT__WS_MAX_MESSAGE_BYTES`).
- **Frontend frame schema coordination:** Who owns the frontend WS client update? It must land before the backend streaming change is deployed.
