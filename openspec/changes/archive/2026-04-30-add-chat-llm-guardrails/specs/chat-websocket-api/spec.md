## MODIFIED Requirements

### Requirement: Inbound messages trigger the booking agent and stream a response
For each text message received on the WebSocket, the handler SHALL:
1. Enforce a maximum message length (configurable, default 4096 bytes); messages exceeding the limit SHALL be rejected with an error frame without invoking the agent
2. Increment a per-connection rate-limit counter; if more than a configurable number of agent calls occur within a rolling window, the excess messages SHALL be rejected with a rate-limit error frame
3. Run `check_input(data, settings.guardrails)`; if `GuardResult.blocked` is `True`, send `{"type": "delta", "content": REDIRECT_MESSAGE}` followed by `{"type": "done"}` and `continue` without persisting the message or invoking the agent
4. Persist the message as `role=customer` via `ChatService`
5. Load full conversation history via `ChatService.get_history()`
6. Convert history to pydantic-ai format via `messages_to_pydantic_ai()`
7. Run the shared `app.state.agent` using `run_stream()` with `BookingDeps` constructed from the current session
8. Stream incremental response tokens as `{"type": "delta", "content": "<chunk>"}` frames
9. Apply `scrub_output(reply_text, settings.guardrails)` to the fully-assembled response before persistence and delivery
10. Persist the scrubbed agent response as `role=assistant`
11. Send `{"type": "done"}` to signal completion

#### Scenario: Full round-trip with streaming
- **WHEN** a customer sends "What's available for a Classic Facial on Friday?"
- **THEN** the client receives multiple delta frames followed by a done frame containing the agent's availability response

#### Scenario: Message persisted before and after agent run
- **WHEN** a message is sent and the agent responds
- **THEN** both the customer message and the fully-assembled assistant response are stored in the `messages` table

#### Scenario: Oversized message rejected without agent call
- **WHEN** a client sends a message exceeding the max length
- **THEN** an error frame is returned and no LLM call is made

#### Scenario: Rate-limited message rejected
- **WHEN** a client sends messages faster than the configured rate limit allows
- **THEN** excess messages receive a rate-limit error frame and no LLM call is made

#### Scenario: Injection-pattern message receives redirect without agent call
- **WHEN** a customer sends a message matching a prompt-injection pattern
- **THEN** the client receives the generic redirect message as a delta frame and the agent is NOT invoked

#### Scenario: PII in agent reply is scrubbed before delivery
- **WHEN** the agent's reply contains an email or phone number
- **THEN** the stored message and the delta frames sent to the client both contain `[REDACTED]` in place of the PII
