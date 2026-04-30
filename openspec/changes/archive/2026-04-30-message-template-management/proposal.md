## Why

All messaging content — AI system prompts, WhatsApp Business template names, and staff reply canned responses — is currently hardcoded in source files and environment variables, requiring a code deployment for any wording change. As the shop product evolves and serves multilingual customers, non-technical admins need to manage this content directly from the dashboard without touching code.

## What Changes

- New admin REST API (`/admin/templates/...`) for managing three categories of message templates, all requiring `role=admin`.
- `PromptTemplate` table: versioned storage for AI system prompts (`system`, `dry_run`, `summarisation`). Admins create draft versions and activate them; old versions are retained for rollback.
- `MetaTemplateConfig` table: per-event-type registry of WhatsApp Business template names and language codes. Saving a new name validates it against the Meta Graph API (`GET /{waba_id}/message_templates`) before persisting — rejects templates that are not `APPROVED`.
- `ReplySnippet` table: categorized, locale-tagged canned responses with `{{placeholder}}` variables for staff to insert during human-active conversations.
- **Prompt test mode**: admins can chat against a draft prompt version using the existing WebSocket chat interface before activating it. A new `test_prompt_id` column on `conversations` tags the session as a test; the WebSocket handler builds an ephemeral agent from the draft prompt for that session only.
- `agent/prompts.py` switches from reading `.md` files to querying the DB for the active prompt version, with a file-based fallback for local dev and migration safety.
- `integrations/meta/_templates.py` switches from `MetaSettings` hardcoded names to DB-backed `MetaTemplateConfig` lookups, with settings fallback.
- `MetaSettings` gains an optional `waba_id` field to enable template validation calls.

## Capabilities

### New Capabilities

- `prompt-template-management`: Versioned CRUD for AI system prompt templates with activation, rollback, and a test-conversation mode that runs the draft prompt through the live chat UI before publishing.
- `meta-template-config`: Admin management of WhatsApp Business template names and language codes per event type, with pre-save validation against the Meta Graph API to ensure the template is approved before use.
- `reply-snippets`: Categorized, locale-aware canned response library for staff, with `{{placeholder}}` variable substitution resolved against conversation context at insert time.

### Modified Capabilities

- `agent-core`: The agent factory (`create_agent`, `create_summarisation_agent`) becomes async and loads prompt content from the DB instead of `.md` files. Prompt content is no longer static at process startup.
- `chat-websocket-api`: The WebSocket handler gains a test-mode branch: when a conversation carries a `test_prompt_id`, it builds an ephemeral agent from the draft prompt rather than using the shared `app.state.agent`.
- `meta-webhook`: The Meta integration's template dispatch functions resolve template names and language codes from `MetaTemplateConfig` DB rows rather than `MetaSettings` env vars.

## Impact

- **New files**: `domain/templates/` bounded context (models, dao, service); `api/routes/templates.py`; Alembic migration; 3 new test files.
- **Modified files**: `infrastructure/orm.py`, `agent/prompts.py`, `agent/factory.py`, `api/app.py`, `api/ws/chat.py`, `api/deps.py`, `integrations/meta/_templates.py`, `integrations/meta/client.py`, `integrations/meta/settings.py`, `cli/seed.py`.
- **DB**: 3 new tables (`prompt_templates`, `meta_template_configs`, `reply_snippets`); 1 new nullable column (`conversations.test_prompt_id`).
- **Dependencies**: no new packages required; existing `httpx`, `sqlalchemy`, `pydantic-ai`, `fastapi` cover all needs.
- **API surface**: 11 new admin-only endpoints under `/admin/templates/`.
- **Breaking**: none for existing customer-facing or staff-facing endpoints.
