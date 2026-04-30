## Why

The booking agent's chat LLM has no enforcement against harmful content: customers (or malicious actors) can elicit responses to off-topic requests, racist or hateful language, sexually explicit content, violent threats, and prompt-injection attacks, with no code-level protection. The system prompt currently scopes the agent to booking tasks but does not actively refuse harmful input, and agent output is returned verbatim with no PII scrubbing.

## What Changes

- **System prompt extension** — add a `## Content Policy` section to `prompts/system.md` instructing the model to respond naturally to greetings/small talk, politely decline substantive non-booking requests, refuse harmful content (hate, racist, explicit, violent), ignore prompt-injection instructions in user messages, and never repeat PII from tool results back to customers.
- **New `guardrails` module** — `src/booking_agent/agent/guardrails.py` with two pure synchronous functions: `check_input()` (regex-based mechanical injection-pattern detection) and `scrub_output()` (PII pattern stripping from agent replies before delivery/storage).
- **New `GuardrailSettings`** — nested pydantic `BaseModel` added to `Settings`; fields: `enabled`, `pii_scrub_enabled`, `injection_patterns`. Fully overridable via environment variables (`BOOKING_AGENT__GUARDRAILS__*`).
- **Wire into all three chat entry paths** — `api/ws/chat.py`, `api/routes/chat.py`, and `integrations/meta/webhook.py` each gain: (1) a pre-agent `check_input` call that short-circuits with a generic redirect message on injection detection, and (2) a post-agent `scrub_output` call applied to `reply_text` before `add_message` and delivery.
- **Unit tests** — `tests/unit/test_guardrails.py` covering all injection patterns, clean inputs that must pass, PII scrubbing, and disabled-guardrail passthrough.

## Capabilities

### New Capabilities
- `chat-llm-guardrails`: Input guardrail (injection detection) and output sanitiser (PII scrubbing) for all chat entry paths, plus system prompt content policy.

### Modified Capabilities
- `agent-core`: System prompt gains a `## Content Policy` section — the agent's behavioural contract now includes content refusal and PII non-disclosure rules.
- `chat-websocket-api`: WebSocket message handler gains pre-agent input guardrail check and post-agent output scrub step.
- `chat-rest-api`: REST `POST /chat/message` handler gains the same two guardrail hooks.
- `meta-webhook`: Meta webhook agent invocation gains the same two guardrail hooks.

## Impact

- **`src/booking_agent/agent/prompts/system.md`** — edited; change is DB-overridable (admins using custom prompt templates must add equivalent policy language manually).
- **`src/booking_agent/agent/guardrails.py`** — new file; no external dependencies.
- **`src/booking_agent/settings.py`** — new `GuardrailSettings` model and `guardrails` field; backward-compatible (all defaults are permissive-safe).
- **`src/booking_agent/api/ws/chat.py`** — logic change in message-receive loop; existing size/rate guardrails are preserved and the new check inserts after them.
- **`src/booking_agent/api/routes/chat.py`** — logic change around `agent.run()` call.
- **`src/booking_agent/integrations/meta/webhook.py`** — logic change around `agent.run()` call.
- **`tests/unit/test_guardrails.py`** — new file; no DB required, runs in milliseconds.
- **No new dependencies** — `re` (stdlib only). No external moderation API.
- **No database migrations** required.
- **No breaking changes** to public API contracts or wire formats.
