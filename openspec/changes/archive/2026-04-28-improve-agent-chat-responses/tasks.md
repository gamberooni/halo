## 1. Settings & Deps

- [x] 1.1 Add `shop_name: str = "Glow Spa"`, `ws_max_message_bytes: int = 4096`, and `ws_max_calls_per_minute: int = 20` fields to `Settings` in `src/booking_agent/settings.py`; corresponding env vars are `BOOKING_AGENT__SHOP_NAME`, `BOOKING_AGENT__WS_MAX_MESSAGE_BYTES`, `BOOKING_AGENT__WS_MAX_CALLS_PER_MINUTE`
- [x] 1.2 Add `session: AsyncSession` field to `BookingDeps` dataclass in `src/booking_agent/deps.py`
- [x] 1.3 Update all three `BookingDeps(...)` construction sites (`cli/main.py`, `api/ws/chat.py`, `api/routes/chat.py`) to pass `session=session`

## 2. ServiceDAO — Fuzzy Name Search

- [x] 2.1 Add `search_by_name(self, query: str) -> list[Service]` method to `ServiceDAO` in `src/booking_agent/domain/services/dao.py` using `WHERE name ILIKE '%query%' AND is_active = true ORDER BY name`

## 3. Availability — Fix Employee Fallback Bug

- [x] 3.1 In `AvailabilityService.check_slots()` (`src/booking_agent/domain/availability/service.py`), remove the global-rules fallback when `employee_id` is provided and the employee has no rules for the day — return `[]` instead

## 4. Chat — Message History Reconstruction

- [x] 4.1 In `messages_to_pydantic_ai()` (`src/booking_agent/domain/chat/service.py`), enforce strict alternating `ModelRequest`/`ModelResponse` sequence — skip any consecutive same-role messages to prevent pydantic-ai validation errors

## 5. Agent — System Prompt & create_agent() Signature

- [x] 5.1 Rewrite `SYSTEM_INSTRUCTIONS` in `src/booking_agent/agent.py` as an f-string template with `{shop_name}`, `{today_date}`, `{timezone}` placeholders; add shop persona, services-discovery guidance, and bullet-point formatting instruction; remove internal admin vocabulary from the customer-facing actions section
- [x] 5.2 Add `[INTERNAL DATA]` marker guidance to the system prompt instructing the agent never to relay content after the marker to customers
- [x] 5.3 Update `create_agent()` signature to accept `shop_name: str`, `today_date: str`, `timezone: str`, `dry_run: bool = False`; interpolate them into the system prompt; include dry-run section only when `dry_run=True`
- [x] 5.4 Replace all `Optional[str]` with `str | None` throughout `agent.py`

## 6. Agent — Tool Response Refactor (ID Leakage)

- [x] 6.1 Refactor `_list_services` to return display text (name + duration, no IDs) followed by `[INTERNAL DATA]` block with full service IDs
- [x] 6.2 Refactor `_find_available_employees` to return display text (employee name + slots, no IDs) followed by `[INTERNAL DATA]` block with full employee and service IDs
- [x] 6.3 Refactor `_list_appointments` to return display text (title + times, no IDs) followed by `[INTERNAL DATA]` block with full appointment IDs
- [x] 6.4 Refactor `_list_employees` to return display text (name + email, no IDs) followed by `[INTERNAL DATA]` block with full employee IDs
- [x] 6.5 Refactor `_get_availability_rules` to remove truncated rule IDs from display output
- [x] 6.6 Refactor `_create_employee` and `_create_service` confirmation strings to omit truncated IDs (full IDs in `[INTERNAL DATA]` block)
- [x] 6.7 Update `_create_employee` and `_list_employees` to use `ctx.deps.session` instead of `ctx.deps.booking.session`
- [x] 6.8 Update `_create_service` and `_list_services` to use `ctx.deps.session` instead of `ctx.deps.booking.session`

## 7. Agent — Friendly Error Messages

- [x] 7.1 In `_find_available_employees`, replace raw `str(e)` with a customer-friendly message when `ValueError` contains a UUID (e.g. "That service could not be found. Try searching by name.")
- [x] 7.2 In `_smart_book`, replace raw `str(e)` with a customer-friendly message for employee-not-assigned and service-not-found errors
- [x] 7.3 In `_cancel_appointment`, replace raw `str(e)` with a customer-friendly message for not-found and already-cancelled errors

## 8. Agent — New _search_service Tool

- [x] 8.1 Implement `_search_service(ctx: RunContext[BookingDeps], name: str) -> str` in `agent.py` — calls `ServiceService` (via `ctx.deps.session`) which calls `ServiceDAO.search_by_name()`; returns display text + `[INTERNAL DATA]` block with full service IDs
- [x] 8.2 Register `_search_service` on the agent in `create_agent()`

## 9. Agent — Update Call Sites for New Signature

- [x] 9.1 Update `cli/main.py` `_run()` to call `create_agent(shop_name=settings.shop_name, today_date=datetime.now(tz).strftime("%A, %B %d, %Y"), timezone=settings.timezone, dry_run=dry_run, ...)`
- [x] 9.2 Update `api/app.py` lifespan to call `create_agent(shop_name=settings.shop_name, today_date=..., timezone=settings.timezone, ...)`

## 10. CLI — Session Lifecycle Fix

- [x] 10.1 In `cli/main.py`, move `async with db.session() as session:` and service/deps construction inside the `_run_repl()` loop body so a fresh session is opened each turn
- [x] 10.2 Ensure `history: list[ModelMessage]` is maintained across turns as a local variable outside the loop (not reset each turn)

## 11. Escalation — Shared Module

- [x] 11.1 Create `src/booking_agent/api/_escalation.py` and move `_handle_escalation(conversation_id, reason, chat_svc, app_state)` into it from `ws/chat.py`
- [x] 11.2 Update `api/ws/chat.py` to import `_handle_escalation` from `api/_escalation.py`
- [x] 11.3 In `api/routes/chat.py` `send_message`, after receiving the agent response, detect `reply_text.startswith("ESCALATE_TO_HUMAN:")`, call `_handle_escalation`, and return the customer-friendly holding message in the HTTP response instead of the sentinel string

## 12. WebSocket — PENDING_HUMAN Message Persistence

- [x] 12.1 In `api/ws/chat.py`, before sending the holding message when `status == PENDING_HUMAN`, call `await chat_svc.add_message(conversation_id, MessageRole.CUSTOMER, data)`
- [x] 12.2 In `api/ws/chat.py`, before sending the informational message when `status == HUMAN_ACTIVE`, call `await chat_svc.add_message(conversation_id, MessageRole.CUSTOMER, data)`

## 13. WebSocket — active_connections Fix

- [x] 13.1 Replace `active_connections: dict = getattr(websocket.app.state, "active_connections", {})` with direct access `websocket.app.state.active_connections` in `api/ws/chat.py`

## 14. WebSocket — Rate Limiting & Message Length Cap

- [x] 14.1 Import `settings` at the top of `api/ws/chat.py`; read `settings.ws_max_message_bytes` and `settings.ws_max_calls_per_minute` (no module-level constants)
- [x] 14.2 At the top of the message-receive loop, check `len(data) > settings.ws_max_message_bytes`; if exceeded, send `{"type": "error", "content": "Message too long."}` and `continue` without persisting or calling the agent
- [x] 14.3 Add per-connection rate-limit tracking (`calls_this_minute: int`, `window_start: float`) before the loop; check against `settings.ws_max_calls_per_minute` each turn; reject with `{"type": "error", "content": "Too many messages. Please wait a moment."}` and `{"type": "done"}` when limit is exceeded

## 15. WebSocket — Streaming Output

- [x] 15.1 Replace `result = await agent.run(data, deps=deps, message_history=agent_history)` with `async with agent.run_stream(data, deps=deps, message_history=agent_history) as streamed:` in `api/ws/chat.py`
- [x] 15.2 Iterate over `streamed.stream_text(delta=True)`, sending each chunk as `{"type": "delta", "content": chunk}` via `websocket.send_json()`
- [x] 15.3 After streaming completes, assemble the full response text via `await streamed.get_output()` and persist it as the assistant message
- [x] 15.4 Send `{"type": "done"}` in a `finally` block to guarantee it is always the last frame
- [x] 15.5 On exception mid-stream, send `{"type": "error", "content": "Sorry, something went wrong. Please try again."}` before the `done` frame
- [x] 15.6 Move the six import statements (`BookingDeps`, services) from inside the loop to the top of `api/ws/chat.py`
- [x] 15.7 Move service object construction (`AppointmentService`, `AvailabilityService`, `SmartBookingService`, `BookingDeps`) outside the per-message loop (construct once per connection)

## 16. Frontend — WebSocket Frame Schema Update

- [x] 16.1 Update the customer chat UI WebSocket client (`frontend/`) to handle `{"type": "delta", "content": "..."}` frames by appending tokens to the message bubble
- [x] 16.2 Update the client to treat `{"type": "done"}` as the signal to finalise the message bubble
- [x] 16.3 Update the client to handle `{"type": "error", "content": "..."}` frames as inline error messages
- [x] 16.4 Remove handling of the old `{"role": "assistant", "content": "..."}` single-shot frame format

## 17. Frontend — Chat Input Improvements

- [x] 17.1 Install emoji-mart packages: run `npm install @emoji-mart/react @emoji-mart/data` in `frontend/`
- [x] 17.2 Rewrite `frontend/src/pages/chat/ChatInput.tsx`: replace `<input type="text">` with `<textarea rows={1}>`; add `onKeyDown` handler (plain Enter → submit + `preventDefault`, Shift+Enter → default newline); add auto-resize via `onInput` setting `el.style.height = "auto"` then `el.style.height = el.scrollHeight + "px"`; restyle with `rounded-2xl min-h-[40px] max-h-32 resize-none overflow-y-auto py-2`; reset height on send
- [x] 17.3 Add emoji picker to `ChatInput.tsx`: `Smile` icon button from `lucide-react` toggles a floating `<Picker>` from `@emoji-mart/react` positioned above the input bar; on emoji select, insert emoji at cursor position using `selectionStart`/`selectionEnd` and restore focus; `useRef` + `useEffect` `mousedown` listener closes picker on click-outside
- [x] 17.4 In `frontend/src/pages/chat/ConversationThread.tsx`, add `whitespace-pre-wrap` Tailwind class to message `<p>` elements so Shift+Enter newlines render correctly in bubbles

## 18. Frontend — WebSocket Streaming Frame Handling

- [x] 18.1 Update `frontend/src/lib/useWebSocket.ts`: on `{"type": "delta", "content": "..."}` frame, push a new in-progress assistant message on first delta then append subsequent deltas to it; on `{"type": "done"}` frame, mark the in-progress message as final; on `{"type": "error", "content": "..."}` frame, set the in-progress bubble content to the error text and mark final
- [x] 18.2 Retain handling for `{"role": "staff", "content": "..."}` frames (unchanged — staff push messages do not go through the streaming path)
- [x] 18.3 Remove handling for the old `{"role": "assistant", "content": "..."}` single-shot frame format once backend streaming is deployed

## 19. Tests

- [x] 19.1 Add unit test for `ServiceDAO.search_by_name` — verifies case-insensitive match, inactive services excluded
- [x] 19.2 Add unit test for `AvailabilityService.check_slots` with `employee_id` — verifies no fallback to global rules when employee has no rules for the day
- [x] 19.3 Add unit test for `messages_to_pydantic_ai` — verifies alternating sequence enforcement with consecutive same-role messages skipped
- [x] 19.4 Add integration test for `_search_service` tool — verifies fuzzy match returns correct service and `[INTERNAL DATA]` block
- [x] 19.5 Add integration test for WebSocket streaming — verifies delta frames are sent and `done` frame is always last
- [x] 19.6 Add integration test for `PENDING_HUMAN` message persistence — verifies customer message is stored even when conversation awaits a human
- [x] 19.7 Add unit test for HTTP `send_message` escalation — verifies sentinel is not returned raw to caller
- [x] 19.8 Update existing `create_agent()` tests to pass new `shop_name`, `today_date`, `timezone` arguments
