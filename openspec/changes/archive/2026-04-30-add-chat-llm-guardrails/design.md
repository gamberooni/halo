## Context

The booking agent is a pydantic-ai `Agent[BookingDeps, str]` that handles customer chat via three entry paths: WebSocket (`api/ws/chat.py`), HTTP REST (`api/routes/chat.py`), and Meta webhooks (`integrations/meta/webhook.py`). Today, user messages travel directly from these handlers into `agent.run()` / `agent.run_stream()` with no content inspection, and agent replies are stored and delivered verbatim with no post-processing.

The WebSocket path already has two mechanical guardrails (message size limit, per-minute rate limit) established as the pattern for pre-agent checks. This design follows that same pattern and extends it to cover content safety.

The system prompt scopes the agent to booking tasks but contains no instructions to actively refuse harmful content, resist prompt injection, or suppress PII in its output.

## Goals / Non-Goals

**Goals:**
- Block mechanical prompt-injection attempts (regex, pre-agent, synchronous, zero latency)
- Instruct the model via system prompt to refuse harmful/off-topic content and resist injection
- Prevent the agent from leaking or acting on any customer's data except the authenticated customer in the current conversation
- Scrub email addresses and phone numbers from agent output before storage and delivery
- Consistent behaviour across all three chat entry paths
- All guardrail behaviour configurable via `pydantic-settings` environment variables
- Rate-limit the `/chat/message` HTTP endpoint to prevent abuse, following the existing `slowapi` pattern
- No new runtime dependencies

**Non-Goals:**
- External moderation API integration (Azure Content Safety, OpenAI Moderation) — deferred
- Per-conversation guardrail configuration
- Admin UI for managing content rules
- Blocking greetings or harmless small talk
- Detecting off-topic content programmatically — the system prompt handles this

## Decisions

### Decision 1: System prompt as primary content filter, regex only for injection

**Chosen:** Extend the system prompt with a `## Content Policy` section for hate/racism/explicit/violence/off-topic. Use regex only for mechanical injection patterns.

**Alternatives considered:**
- *Pre-flight LLM classifier* — call a cheap model to label input before the main agent run. Rejected: adds 200–500 ms latency and per-message cost on every turn; false-positive risk disrupts legitimate customers.
- *Regex for all categories* — write patterns for racist language, explicit content, etc. Rejected: extremely high false-positive rate; language is ambiguous and context-dependent; the LLM is vastly better at nuanced categorisation.
- *External moderation API* — Azure Content Safety or OpenAI Moderation. Rejected for this iteration: adds a hard external dependency, latency, and cost; establishes a migration path as a future upgrade.

**Rationale:** The model already understands context and nuance. System prompt instructions for hate/racism/explicit/violence/off-topic have near-zero false-positive risk and add no latency. Regex is reserved for the narrow class of mechanical injection strings that are clearly adversarial and reliably pattern-matchable regardless of context.

---

### Decision 2: `guardrails.py` as a standalone pure module

**Chosen:** New `src/booking_agent/agent/guardrails.py` with pure synchronous functions and no I/O. The module owns `GuardResult`, `check_input()`, `scrub_output()`, and `REDIRECT_MESSAGE`. `GuardrailSettings` lives in `settings.py` as a pydantic `BaseModel` (consistent with all other settings sections).

**Alternatives considered:**
- *Inline the checks in each handler* — copy-paste logic into all three entry paths. Rejected: violates DRY; any pattern update requires editing three files.
- *Middleware / FastAPI dependency* — inject as a FastAPI `Depends`. Rejected: doesn't cover the Meta webhook path (not a FastAPI route in the same sense) or the WebSocket path cleanly; pure functions are simpler and easier to unit-test.
- *pydantic-ai output validator* — use the Agent's built-in result validation. Rejected: pydantic-ai result validators run on structured output types; this agent returns `str`, making a validator awkward and less portable across entry paths.

**Rationale:** Pure functions with no side effects are trivially unit-testable, import anywhere, and impose no framework coupling. The `settings.py` placement for `GuardrailSettings` keeps the established pattern for all configuration.

---

### Decision 3: Default injection patterns in `guardrails.py`, overridable via settings

**Chosen:** `_DEFAULT_INJECTION_PATTERNS` list lives in `guardrails.py`. `GuardrailSettings.injection_patterns` is an empty list by default; when non-empty it fully replaces the defaults (no merge). `check_input` resolves: use `cfg.injection_patterns` if non-empty, else `_DEFAULT_INJECTION_PATTERNS`.

**Alternatives considered:**
- *Patterns only in settings* — put defaults in `settings.py`. Rejected: settings should declare schema, not embed domain logic. Regex strings in env variables are error-prone.
- *Merge settings patterns with defaults* — additive. Rejected: makes it impossible to remove a built-in default that causes false positives in a specific deployment.

**Rationale:** Code-resident defaults are version-controlled and reviewable. Operator override via env completely replaces them when needed (e.g. a deployment that wants stricter or more permissive rules).

---

### Decision 4: PII scrubbing on agent output only, not on stored customer input

**Chosen:** `scrub_output()` is called on `reply_text` (the agent's reply) only — before `add_message` and before delivery to the client. Customer messages are stored as-is.

**Rationale:** The risk is the agent leaking PII it absorbed from tool results (e.g. a customer's stored phone number from the DB) back to a potentially different customer or channel. Customers typing their own contact details into the chat is not a leak risk — it is expected input. Scrubbing stored customer messages would destroy useful data for support and audit purposes.

---

### Decision 5: Generic redirect message, same for all guardrail triggers

**Chosen:** A single `REDIRECT_MESSAGE` constant is returned for all `check_input` blocks. It does not reveal whether an injection was detected, does not describe the detection mechanism, and does not vary by pattern matched.

**Rationale:** Leaking information about detection rules (e.g. "injection attempt detected") helps adversaries tune their attacks. A generic redirect is indistinguishable from a normal off-topic redirect handled by the system prompt.

---

### Decision 6: Blocked messages are persisted with a `blocked` role

**Chosen:** When `check_input` returns `blocked=True`, the handler persists the customer's message using a new `MessageRole.BLOCKED` enum value before returning `REDIRECT_MESSAGE`. This preserves a forensic trail of injection attempts without displaying them in the normal chat flow.

**Alternatives considered:**
- *Drop blocked messages entirely* — no persistence. Rejected: operators have no visibility into attack volume, frequency, or patterns; inability to retrospectively investigate a breach or tune detection rules.
- *Separate `blocked_messages` table* — isolate blocked content from the main `messages` table. Rejected for this iteration: adds a migration, new ORM model, new DAO, and new service method for a narrow concern. A dedicated table can be introduced later if the volume of blocked messages justifies separation.
- *Persist with metadata flag on existing role* — store as `MessageRole.CUSTOMER` with a `is_blocked: bool` metadata column. Rejected: requires a schema migration for the metadata column and risks blocked messages leaking into the conversation history returned to the agent or client. A distinct role is cleaner for filtering.

**Rationale:** A new `BLOCKED` role value requires only an enum addition (no migration if using a string-backed enum; the existing `role` column stores strings). Blocked messages are excluded from `messages_to_pydantic_ai` history conversion by filtering on role, so they never enter the agent's context. The admin/staff UI can display blocked messages with a visual indicator for security monitoring. This gives operators immediate visibility into injection attack patterns without additional infrastructure.

---

### Decision 7: Rate-limit `/chat/message` via slowapi, keyed by `(IP, conversation_id)`

**Chosen:** Add a `@limiter.limit(settings.chat.message_rate_limit, key_func=...)` decorator to the `send_message` endpoint in `api/routes/chat.py`, using the existing `slowapi` `Limiter` instance from `api/limiter.py`. Define a custom `key_func` that returns `f"{get_remote_address(request)}:{body.conversation_id}"` so the rate limit bucket is per-IP-per-conversation. Add `message_rate_limit: str = "20/minute"` to `ChatSettings` in `settings.py`, alongside the existing `ws_max_calls_per_minute`.

**Alternatives considered:**
- *IP-only key* — key on remote address alone. Rejected: multiple legitimate customers behind the same NAT/proxy share an IP and share the rate limit; a single heavy user on a shared network can exhaust the bucket for everyone else. Per-conversation scoping isolates each conversation's quota.
- *Per-conversation rate limit (no IP)* — key on `conversation_id` only. Rejected: a single bad actor can create many conversations to bypass; including IP prevents one client from flooding multiple conversations simultaneously.
- *FastAPI middleware-level rate limit* — apply globally via middleware. Rejected: over-broad; different endpoints have different acceptable rates (e.g. `GET /conversations` can tolerate higher throughput). Per-endpoint decorators give fine-grained control, matching the existing auth-route pattern.
- *Token-bucket / custom rate limiter* — build a Redis-backed limiter. Rejected: `slowapi` is already a project dependency and is used by auth routes; no need for a second rate-limiting mechanism.

**Rationale:** The `(IP, conversation_id)` composite key is the sweet spot: it prevents a single client from flooding any one conversation while allowing the same IP to use multiple conversations at normal speed (e.g. a receptionist managing several customer chats). The project already has `slowapi` integrated (see `api/app.py` exception handler, `api/limiter.py`, and auth route decorators). Using the same pattern for `/chat/message` is consistent, requires no new dependencies, and the limit is configurable via environment variable (`BOOKING_AGENT__CHAT__MESSAGE_RATE_LIMIT`). The default of 20/minute matches the existing WebSocket limit (`ws_max_calls_per_minute: int = 20`). The endpoint signature already accepts `request: Request` so the `Request` object is available for `slowapi`. The `ChatMessageRequest` body provides `conversation_id` for the composite key.

---

### Decision 8: Bind customer identity into `BookingDeps`, enforce data isolation in tools and prompt

**Chosen:** Add `customer_id: str` to `BookingDeps`. All three entry paths (WebSocket, HTTP REST, Meta webhook) already resolve the conversation object — thread `conversation.customer_id` into `BookingDeps` at construction time. The system prompt gains a `## Customer Identity & Data Isolation` section instructing the model that it is serving a specific customer and must never reveal, query, or modify data belonging to any other customer. Tools that return customer-scoped data are updated to filter by `ctx.deps.customer_id` at the code level (not prompt level):

- `list_appointments`: filter results to only appointments belonging to `ctx.deps.customer_id`
- `cancel_appointment`: verify the appointment belongs to `ctx.deps.customer_id` before cancelling; return an error if ownership does not match
- `smart_book` / `smart_book_any`: accept `customer_email` and `customer_name` from the caller but validate they resolve to the same customer as `ctx.deps.customer_id`; if the email/name resolves to a different customer, refuse and return an error

**Alternatives considered:**
- *Prompt-only enforcement* — instruct the model not to look up other customers' data without code-level checks. Rejected: the model can be manipulated via prompt injection to ignore instructions; code-level enforcement is the hard security boundary.
- *Database Row-Level Security (RLS)* — PostgreSQL RLS policies that enforce `customer_id` filtering at the query level. Rejected: significant infrastructure complexity; all queries must set a session variable first; incompatible with the current repository pattern that shares sessions across operations; overkill when application-level filtering is sufficient.
- *FastAPI dependency for customer auth* — inject a dependency that resolves the customer and validates ownership on every request. Rejected: doesn't cover the WebSocket loop (long-lived) or the Meta webhook path; `BookingDeps` already travels into every tool call, making it the natural enforcement point.

**Rationale:** Customer data isolation is a hard security requirement that cannot rely on model compliance alone. By threading `customer_id` through `BookingDeps`, every tool has a trusted, tamper-proof identity it can use to scope queries and reject cross-customer operations — even if the model is compromised by injection. The system prompt section serves as a first line of defence for cases where the model is choosing *which tool to call*, but the code-level checks in each tool are the authoritative enforcement layer. This is a defence-in-depth approach: prompt-level + code-level + PII scrubber output layer.

## Risks / Trade-offs

**[Risk] System prompt content policy relies on model compliance** → The model may occasionally fail to refuse harmful content despite instructions, especially for sophisticated adversarial prompts. Mitigation: the prompt is the primary layer for nuanced content; the code layer handles only the narrow, reliably-detectable injection class. An external moderation API can be added as a future hardening layer.

**[Risk] Regex injection patterns produce false positives on legitimate messages** → A customer asking "act as my booking agent and help me" would be blocked. Mitigation: patterns are anchored to the most unambiguous adversarial phrases. The default list is kept small and conservative. Operators can override via env if a pattern causes issues in practice.

**[Risk] PII scrubber over-redacts booking confirmation text** → A confirmation like "Your appointment is at 10am on +60123456789" would have the phone redacted. Mitigation: the agent is instructed by the system prompt not to repeat PII from tool results, so this case should be rare. The scrubber is a safety net, not the primary control.

**[Risk] DB-overridden system prompts lose the content policy** → Admins who have stored a custom active prompt template via the `PromptTemplate` table will not automatically get the new Content Policy section. Mitigation: document the requirement in the admin UI and in the default template seed. This is noted in the proposal's Impact section.

**[Risk] Meta webhook path has no message size limit** → Unlike the WebSocket path, Meta webhook messages have no byte-length guard. The guardrail hooks added here do not fix that gap. Mitigation: Meta's own platform enforces message length limits upstream; this is acceptable for now and noted as a follow-on.

**[Risk] Customer ID in `BookingDeps` could be spoofed if a handler passes the wrong value** → If a bug in one of the three entry paths threads the wrong `conversation.customer_id` into deps, the agent would serve the wrong customer's data. Mitigation: the conversation is always resolved from the database by ID before deps construction, so `customer_id` comes from a trusted server-side record, not from client input. Unit tests in each entry path will assert the correct `customer_id` is passed.

**[Risk] Tool-level customer scoping adds latency for ownership checks** → `cancel_appointment` and booking tools must perform an additional DB lookup to verify ownership before acting. Mitigation: these are primary-key lookups (O(1)); the latency is negligible compared to the LLM call that precedes them. The security benefit far outweighs the cost.

## Migration Plan

1. Deploy is backward-compatible — all new settings fields have safe defaults (`enabled=True`, `pii_scrub_enabled=True`, `injection_patterns=[]`, `message_rate_limit="20/minute"`).
2. No database migrations required.
3. Admins with custom active prompt templates should manually add the Content Policy section to their template after deployment.
4. To disable guardrails in an environment (e.g. a test harness): set `BOOKING_AGENT__GUARDRAILS__ENABLED=false`.
5. Rollback: revert the three handler files and `guardrails.py`; the settings change is backward-compatible and can be left in place.

## Open Questions

- Should the content policy section of the system prompt be surfaced and editable in the admin UI's prompt template editor? Deferred — the template editor already supports full prompt replacement; a separate "policy section" UI is a product decision.
