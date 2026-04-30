## 1. Database Schema

- [x] 1.1 Add `PromptTemplate` ORM model to `infrastructure/orm.py` with columns: `id`, `name`, `content`, `version`, `is_active`, `created_at`, `created_by` (FK → users, nullable SET NULL); unique constraint on `(name, version)`
- [x] 1.2 Add `MetaTemplateConfig` ORM model to `infrastructure/orm.py` with columns: `id`, `event_type` (unique), `template_name`, `language_code`, `is_active`, `updated_at`, `updated_by` (FK → users, nullable SET NULL)
- [x] 1.3 Add `ReplySnippet` ORM model to `infrastructure/orm.py` with columns: `id`, `title`, `category`, `content`, `locale`, `is_active`, `created_at`, `created_by` (FK → users, nullable SET NULL), `updated_at`
- [x] 1.4 Add nullable `test_prompt_id` column (FK → prompt_templates, SET NULL) to `Conversation` ORM model in `infrastructure/orm.py`
- [x] 1.5 Add optional `waba_id: str | None = None` field to `MetaSettings` in `integrations/meta/settings.py`
- [x] 1.6 Create Alembic migration `add_template_management_tables` that creates the 3 new tables, adds `conversations.test_prompt_id`, and bulk-inserts seed rows for `prompt_templates` (from `.md` file contents, `version=1`, `is_active=True`) and `meta_template_configs` (from `MetaSettings` defaults)
- [x] 1.7 Run `uv run alembic upgrade head` and verify migration applies cleanly

## 2. Domain Layer — Templates Bounded Context

- [x] 2.1 Create `domain/templates/` package with `__init__.py`
- [x] 2.2 Create `domain/templates/models.py` with `PromptTemplate`, `MetaTemplateConfig`, `ReplySnippet` Pydantic domain models; each with `.new(...)` factory and `.to_orm()` method
- [x] 2.3 Create `domain/templates/dao.py` with `PromptTemplateDAO`: `get_by_id`, `list_all`, `list_by_name`, `get_active_by_name`, `create`, `deactivate_all_by_name`, `activate`
- [x] 2.4 Add `MetaTemplateConfigDAO` to `domain/templates/dao.py`: `get_by_event_type`, `list_all`, `upsert`
- [x] 2.5 Add `ReplySnippetDAO` to `domain/templates/dao.py`: `get_by_id`, `list_filtered` (category, locale, is_active), `create`, `update`, `soft_delete`
- [x] 2.6 Create `domain/templates/service.py` with `TemplateService` dataclass injecting all three DAOs; implement: `get_active_prompt`, `create_prompt_version`, `activate_prompt_version`, `get_meta_config`, `update_meta_config`, `list_snippets`, `create_snippet`, `update_snippet`, `deactivate_snippet`

## 3. Prompt Loading — Agent Factory

- [x] 3.1 Rewrite `agent/prompts.py`: make `load_prompt(name, session)` async; query `PromptTemplateDAO.get_active_by_name(name)` first; fall back to reading the `.md` file if no row is found
- [x] 3.2 Make `create_agent()` in `agent/factory.py` async; add `session: AsyncSession` parameter; replace `load_prompt("system")` call with `await load_prompt("system", session)` (and similarly for `dry_run`)
- [x] 3.3 Make `create_summarisation_agent()` in `agent/factory.py` async; add `session: AsyncSession` parameter; load `summarisation` prompt via `await load_prompt("summarisation", session)`
- [x] 3.4 Update `api/app.py` lifespan: open a DB session, `await create_agent(...)` and `await create_summarisation_agent(...)` with that session, initialize `app.state.prompt_cache = {}`, close the session after agent creation
- [x] 3.5 Update `cli/main.py` REPL and single-message mode to `await create_agent(...)` with a fresh session (already inside `asyncio.run()`)

## 4. Meta Client — Template Validation

- [x] 4.1 Add `get_whatsapp_template(waba_id, template_name, token)` async method to `MetaClient` in `integrations/meta/client.py`; call `GET /{graph_api_version}/{waba_id}/message_templates?name={template_name}&fields=name,status,language`; raise `MetaClientError` if HTTP error or empty result; return a `WhatsAppTemplateInfo` dataclass with `name`, `status`, `language`
- [x] 4.2 Add `WhatsAppTemplateInfo` dataclass to `integrations/meta/client.py`

## 5. Meta Template Dispatch — DB Lookup

- [x] 5.1 Refactor all `_do_send_*` functions in `integrations/meta/_templates.py` to accept `session: AsyncSession`; replace `settings.meta.template_*` and `settings.meta.template_language_code` reads with a `TemplateService(session).get_meta_config(event_type)` call; fall back to `MetaSettings` values when no DB row exists
- [x] 5.2 Update all callers that invoke `_send_booking_confirmation_template`, `_send_booking_cancellation_template`, `_send_appointment_updated_template`, `_send_re_engagement_template` to pass a session (in `domain/appointments/service.py` and `api/routes/chat.py`)
- [x] 5.3 Update the APScheduler reminder job in `integrations/meta/scheduler.py` to open a DB session and pass it to the reminder dispatch function

## 6. Conversation Model — test_prompt_id

- [x] 6.1 Add `test_prompt_id: str | None = None` field to `Conversation` domain model in `domain/chat/models.py`
- [x] 6.2 Update `Conversation.to_orm()` to include `test_prompt_id`
- [x] 6.3 Update `ConversationDAO` (in `domain/chat/dao.py`) `_from_row` / mapper to read `test_prompt_id` from the ORM row
- [x] 6.4 Add `create_test_conversation(customer_id, test_prompt_id)` method to `ChatService` in `domain/chat/service.py`

## 7. WebSocket Handler — Test Mode Branch

- [x] 7.1 At connection open in `api/ws/chat.py`, after loading the conversation, check if `conversation.test_prompt_id` is set; if so, load the draft `PromptTemplate` content from DB and call `await create_agent(...)` to build an ephemeral agent stored in a local variable `test_agent`
- [x] 7.2 In the per-message loop, replace `getattr(websocket.app.state, "agent", None)` with: use `test_agent` if set, else `websocket.app.state.agent`

## 8. Chat REST API — Conversation List Filter

- [x] 8.1 Add `include_test: bool = False` query parameter to `GET /chat/conversations` in `api/routes/chat.py`
- [x] 8.2 Add `list_by_statuses_filtered(statuses, include_test)` (or equivalent) to `ConversationDAO`/`ChatService` that applies `WHERE test_prompt_id IS NULL` when `include_test=False`
- [x] 8.3 Wire the filter into the `list_conversations` route handler

## 9. API Routes — Templates

- [x] 9.1 Add `get_template_service` dependency injector to `api/deps.py` returning `TemplateService(session)`
- [x] 9.2 Create `api/routes/templates.py` with router prefix `/admin/templates`, all routes guarded by `require_admin`
- [x] 9.3 Implement `GET /admin/templates/prompts/variables` — return static list of 3 interpolation variables (`shop_name`, `today_date`, `timezone`) with descriptions
- [x] 9.4 Implement `GET /admin/templates/prompts` — list all prompt versions across all names; each row includes `content` and `token_count_estimate` (computed as `ceil(word_count * 1.3)`)
- [x] 9.5 Implement `GET /admin/templates/prompts/{name}/active` — return active version (with `content`, `token_count_estimate`) plus `previous_version` object (id, version, content of version N-1) or `null`; return 404 if no active version
- [x] 9.6 Implement `POST /admin/templates/prompts` — create new draft version (auto-increment version per name, `is_active=False`)
- [x] 9.7 Implement `PUT /admin/templates/prompts/{id}/activate` — atomically deactivate siblings, activate target, delete from `request.app.state.prompt_cache`
- [x] 9.8 Implement `POST /admin/templates/prompts/{id}/test-conversation` — validate prompt exists, create conversation with `test_prompt_id`, return `{"conversation_id": ...}`
- [x] 9.9 Implement `GET /admin/templates/meta` — list all `MetaTemplateConfig` rows
- [x] 9.10 Implement `PUT /admin/templates/meta/{event_type}` — validate with Meta Graph API when `waba_id` is set (log warning and skip if not), reject non-APPROVED templates with HTTP 422, persist on success
- [x] 9.11 Implement `GET /admin/templates/snippets` — list with `?category`, `?locale`, `?is_active` filters; default `is_active=True`
- [x] 9.12 Implement `GET /admin/templates/snippets/variables` — return static list of 5 supported placeholder variables with descriptions
- [x] 9.13 Implement `POST /admin/templates/snippets` — create snippet
- [x] 9.14 Implement `GET /admin/templates/snippets/{id}` — get one snippet or 404
- [x] 9.15 Implement `PUT /admin/templates/snippets/{id}` — partial update (only provided fields); return 404 for missing id
- [x] 9.16 Implement `DELETE /admin/templates/snippets/{id}` — soft delete (`is_active=False`); return 404 for missing id
- [x] 9.17 Register `templates.router` in `api/app.py`

## 10. Pydantic Request/Response Models

- [x] 10.1 Create `api/models/templates.py` with request/response schemas

## 11. Seeding

- [x] 11.1 Add `seed_templates()` function to `cli/seed.py` that idempotently inserts `PromptTemplate` rows for `system`, `dry_run`, `summarisation` from current `.md` file contents (skip if `version=1` row already exists) and `MetaTemplateConfig` rows from `MetaSettings` defaults (skip if row already exists)
- [x] 11.2 Call `seed_templates()` from the `seed` CLI command

## 12. Tests

- [x] 12.1 Write `tests/integration/test_template_service.py`: cover `create_prompt_version`, `activate_prompt_version` (version scoping, atomic deactivation), `get_active_prompt` (returns active, returns None when absent), `update_meta_config`, snippet CRUD and soft-delete
- [x] 12.2 Write `tests/integration/test_prompt_loading.py`: verify `load_prompt` returns DB content when active row exists; verify file fallback when no row exists
- [x] 12.3 Write `tests/unit/test_meta_client_validation.py`: mock `httpx` responses to cover `get_whatsapp_template` — approved template, non-approved status, template not found, HTTP error
- [x] 12.4 Write `tests/integration/test_templates_api.py`: cover all 12 template endpoints — happy paths, 401/403 auth guards, 404 for missing resources, 422 for Meta validation failures (mock Meta API calls); include `token_count_estimate` assertions on prompt endpoints and `previous_version` field assertions on the active-prompt endpoint
- [x] 12.5 Write `tests/integration/test_prompt_test_mode.py`: create a test conversation via API, connect via WebSocket, verify ephemeral agent is used (assert draft prompt content appears in agent behavior), verify test conversation absent from default list and present with `?include_test=true`
