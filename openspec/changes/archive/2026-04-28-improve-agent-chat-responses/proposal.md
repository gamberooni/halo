## Why

The agent chat experience has multiple interrelated issues that together make the booking assistant unreliable and confusing for customers: internal UUIDs leak into responses, the booking and cancellation flows are broken because truncated IDs are non-functional, the LLM doesn't know today's date or the shop's timezone so it asks customers for them, employee availability has a logic bug that shows unscheduled staff as available, WebSocket message history reconstruction strips all tool context causing conversation amnesia on multi-turn flows, and several silent failures in the server layer lose customer data or let escalations go undetected.

## What Changes

- **System prompt**: Inject shop name/persona, today's date, and configured timezone at `create_agent()` time; add services-discovery guidance so the agent calls `_list_services` for general enquiries; use bullet-point formatting for service listings; remove internal admin vocabulary; conditionally include dry-run section only when `dry_run=True`
- **Tool response format**: Remove all truncated UUID fragments (`id[:8]...`) from human-readable output; return full IDs in a clearly-labelled internal data block the LLM reads for subsequent tool calls but does not relay to customers
- **Fuzzy service search**: New `_search_service(name)` tool backed by `ServiceDAO.search_by_name()` using case-insensitive `ILIKE`, so customers can say "facial" instead of the exact service name
- **Broken ID round-trip fix**: `_list_services`, `_find_available_employees`, and `_list_appointments` now return full usable IDs in their structured output, unblocking `_smart_book` and `_cancel_appointment`
- **Friendly error messages**: `ValueError` strings from domain services that contain raw UUIDs are mapped to human-readable messages before being returned to the LLM
- **Availability fallback bug fix**: An employee with no rules on a given day is treated as unavailable; the system no longer falls back to global hours for unscheduled staff
- **Message history reconstruction fix**: `messages_to_pydantic_ai` is extended to preserve tool call/return message parts when available, preventing LLM context corruption on multi-turn conversations
- **WebSocket streaming**: `agent.run()` replaced with `agent.run_stream()` in the WS handler; tokens are pushed as incremental `{"delta": "..."}` frames with a final `{"done": true}` signal
- **Active connections silent failure fix**: `app.state.active_connections` mutation is guarded to write to the actual state object, not a throwaway dict returned by `getattr` default
- **PENDING_HUMAN message persistence**: Customer messages received while the conversation awaits a human are stored to the DB rather than silently discarded
- **Message length + rate limiting**: Inbound WebSocket messages are capped at a configurable max byte length; a per-connection in-process counter throttles burst LLM calls
- **HTTP escalation sentinel fix**: The HTTP `POST /chat/message` endpoint detects and handles `ESCALATE_TO_HUMAN:` the same way the WebSocket handler does
- **CLI session lifecycle fix**: The CLI REPL opens a new DB session per turn instead of one session for the entire process lifetime

## Capabilities

### New Capabilities
- `agent-response-quality`: System prompt improvements — shop persona, today's date + timezone injection, bullet formatting for services, services-discovery guidance, conditional dry-run section, removal of admin vocabulary from customer-facing prompt
- `agent-service-search`: Fuzzy/name-based service lookup via new `_search_service` tool and `ServiceDAO.search_by_name()` backing method
- `agent-streaming`: WebSocket streaming output using `agent.run_stream()` with incremental delta frames

### Modified Capabilities
- `agent-core`: `create_agent()` signature extended with `shop_name`, `today_date`, `timezone` params; ID exposure removed from all tool return strings; `BookingDeps` gains a direct `session: AsyncSession` field to remove fragile `booking.session` coupling in employee/service tools
- `booking-conversation`: Tool response format change (full IDs in structured inner block, no truncated IDs in display text); new `_search_service` tool registered; `_find_available_employees` and `_smart_book` error messages sanitised; availability fallback logic corrected
- `chat-websocket-api`: Streaming output; active_connections write fix; PENDING_HUMAN message persistence; message length + rate limiting; imports and service object construction moved outside the message loop
- `chat-rest-api`: Escalation sentinel detection added to `POST /chat/message`
- `chat-messaging`: `messages_to_pydantic_ai` preserves tool call/return parts; CLI session lifecycle fix (one session per REPL turn)

## Impact

- **`src/booking_agent/agent.py`**: `create_agent()` signature change (new `shop_name`, `today_date` params); all tool return strings refactored; new `_search_service` tool added; `Optional[str]` → `str | None` throughout
- **`src/booking_agent/deps.py`**: Add `session: AsyncSession` field
- **`src/booking_agent/domain/services/dao.py`**: New `search_by_name(query: str) -> list[Service]` using `ILIKE`
- **`src/booking_agent/domain/availability/service.py`**: `check_slots()` fallback removed — no rules on a day means unavailable
- **`src/booking_agent/domain/chat/service.py`**: `messages_to_pydantic_ai()` updated to carry through tool message parts
- **`src/booking_agent/api/ws/chat.py`**: `agent.run()` → `agent.run_stream()`; active_connections fix; PENDING_HUMAN persistence; message length guard; rate limit counter; module-level imports; service construction outside loop
- **`src/booking_agent/api/routes/chat.py`**: Escalation sentinel detection in `send_message`
- **`src/booking_agent/cli/main.py`**: `_run_repl()` opens a new session per turn
- No DB schema changes; no new third-party dependencies
