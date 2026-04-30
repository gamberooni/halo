## Context

The app hardcodes all outbound messaging content in two places: AI prompts live in `.md` files read at process startup (`agent/prompts.py`), and WhatsApp template names live in `MetaSettings` env vars. Staff have no canned reply library at all. Any content change requires a code change and redeployment.

Three distinct content types need runtime management: (1) the AI system prompt, which governs agent behavior; (2) WhatsApp Business template names and language codes, which are registered externally in Meta Business Manager and must be referenced correctly; (3) staff reply snippets, which are pure UX convenience with no external dependency.

Current constraints from the codebase:
- `create_agent()` is synchronous and called once in the FastAPI lifespan; the agent is stored on `app.state` and shared across all requests.
- The WebSocket handler (`api/ws/chat.py`) reads `websocket.app.state.agent` directly.
- `_templates.py` reads `settings.meta` inline — no injection point for DB-backed config.
- The existing `conversations` table and WebSocket handler already support multiple conversation statuses; adding a test-mode branch is low-risk.

## Goals / Non-Goals

**Goals:**
- Admins can create, version, activate, and test AI prompt changes without redeployment.
- Admins can update WhatsApp template names/language codes with pre-save validation against Meta Graph API.
- Staff can manage a library of categorized, locale-aware canned replies with placeholder variable support.
- All three features are exposed via admin-only REST endpoints and wired into existing infrastructure (DB session pattern, `require_admin` dep, `BaseEntityMixin`).
- Zero disruption to existing customer-facing or staff-facing API surfaces.

**Non-Goals:**
- Editing the body text of WhatsApp Business templates (that lives in Meta Business Manager; we only manage the name reference and language code).
- Per-employee snippet ownership (all snippets are shop-wide).
- Customer-facing locale detection or automatic language routing.
- A WYSIWYG or visual template editor in the dashboard (purely a REST API; UI is out of scope here).
- Prompt A/B testing or traffic splitting across versions.

## Decisions

### 1. Async `load_prompt` with DB-primary, file fallback

**Decision:** `load_prompt(name, session)` becomes `async`, queries `prompt_templates` for the active version first, and falls back to the `.md` file if no DB row exists.

**Rationale:** The file fallback ensures the app starts correctly on a fresh environment before migrations run or before seed data is loaded. Without it, a missing DB row would crash agent creation. The fallback also makes local development (no seed required) continue to work.

**Alternative considered:** Load from file only, require a seed step. Rejected because it adds a hard operational dependency and breaks existing developer workflows.

**Impact on factory:** `create_agent()` and `create_summarisation_agent()` become `async`. The lifespan in `api/app.py` already runs in an async context so this is a one-line change there. The CLI REPL uses `asyncio.run()` already.

### 2. Prompt cache on `app.state` with explicit invalidation

**Decision:** After loading the active prompt from DB at startup, store it in `app.state.prompt_cache: dict[str, str]`. The `PUT /admin/templates/prompts/{id}/activate` endpoint deletes the cache entry for that prompt name after persisting. The next request re-queries the DB and repopulates.

**Rationale:** Avoids a DB round-trip on every agent call. The cache is per-process (acceptable for a single-process deployment). Invalidation is synchronous with the activation write — no eventual consistency window.

**Alternative considered:** No cache; query DB on every agent invocation. Rejected because the WebSocket handler creates a new agent per-message-turn in some code paths and this would add latency unnecessarily.

**Alternative considered:** TTL-based cache expiry. Rejected because it introduces a window where the old prompt is still active after an admin activates a new one, which undermines the point of the feature.

### 3. Ephemeral agent for prompt test mode — built per WebSocket connection, not per message

**Decision:** When `conversation.test_prompt_id` is set, the WebSocket handler calls `await create_agent(...)` once at connection open with the draft prompt content, stores it in a local variable, and uses it for all turns in that session. It is discarded when the WebSocket closes.

**Rationale:** pydantic-ai `Agent` objects are cheap to construct (they hold model config + instructions + tool registrations; no connection pooling). Building once per connection avoids repeated DB queries mid-conversation. The agent must not be stored on `app.state` to avoid contaminating production traffic.

**Alternative considered:** Store draft agents on `app.state` keyed by `prompt_template_id`. Rejected because it creates unbounded memory growth (each draft version would accumulate an agent) and makes test sessions visible to non-test code paths.

### 4. Test conversations excluded from default conversation list

**Decision:** `GET /chat/conversations` adds `?include_test=false` as a default query parameter. Conversations where `test_prompt_id IS NOT NULL` are filtered out unless `include_test=true` is passed.

**Rationale:** Test conversations would otherwise pollute the staff conversation queue. The filter is opt-in so the admin dashboard can retrieve them when needed (e.g., to review test history).

### 5. `MetaTemplateConfig` validation: fail-closed with explicit bypass

**Decision:** `PUT /admin/templates/meta/{event_type}` calls `MetaClient.get_whatsapp_template(waba_id, name, token)` before saving. If `waba_id` is not configured in `MetaSettings`, validation is **skipped with a warning log** rather than blocking the save.

**Rationale:** Some deployments may not have Meta configured at all (web-only shops). Blocking the save when `waba_id` is absent would make Meta template management unusable in those environments. The warning log makes the bypass visible in observability tooling.

**Status check:** Only templates with `status == "APPROVED"` are accepted. `PENDING`, `REJECTED`, and `PAUSED` all return HTTP 422 with a descriptive message including the actual status.

### 6. `ReplySnippet` placeholder resolution is client-side

**Decision:** The API returns snippet content with raw `{{placeholder}}` tokens. The frontend (or staff client) resolves them against the current conversation context. The backend provides a `GET /admin/templates/snippets/variables` endpoint that returns the supported variable names and their descriptions.

**Rationale:** The backend does not have a general-purpose "current conversation context" object in the snippet list endpoint — it would require joining conversations, customers, appointments, and employees. Keeping resolution client-side avoids this coupling and lets the UI show a live preview as the staff member types.

**Alternative considered:** Server-side resolution via `POST /chat/snippets/render` accepting `{snippet_id, conversation_id}`. Deferred to a future iteration; can be added without breaking this design.

### 7. One Alembic migration for all schema changes

**Decision:** All 3 new tables and the `conversations.test_prompt_id` column are created in a single migration. The migration also inserts seed rows for `prompt_templates` (from `.md` file contents) and `meta_template_configs` (from `MetaSettings` defaults) using `op.bulk_insert`.

**Rationale:** Keeps the migration history clean — one logical change, one migration. Seed data in the migration ensures that after `alembic upgrade head` on any existing deployment, the app immediately has valid active prompts and does not fall back to files unexpectedly.

**Rollback:** `downgrade()` drops the 3 tables and the column. Seed rows are removed automatically via `DROP TABLE`.

## Risks / Trade-offs

- **Prompt edit breaks agent behavior** → Mitigation: test-conversation mode lets admins verify behavior before activating. Rollback is one API call (`PUT /activate` on a previous version).
- **Single-process prompt cache is stale after hot-reload** → Mitigation: acceptable for the current single-process `uvicorn` deployment. If multi-process deployment is adopted later, the cache strategy must be revisited (e.g., Redis or no-cache).
- **Meta Graph API unavailable during template save** → Mitigation: `MetaClientError` on the validation call returns HTTP 422 with a clear message. The admin can retry or temporarily remove `waba_id` from settings to bypass validation.
- **Test conversations accumulate in DB** → Mitigation: they are soft-excluded from the default conversation list and can be purged via a future maintenance job. No immediate cleanup mechanism is built in this iteration.
- **`create_agent` becoming async is a cross-cutting change** → Mitigation: the only two call sites are `api/app.py` lifespan (already async) and `cli/main.py` (already wrapped in `asyncio.run()`). No other callers exist.

## Migration Plan

1. Deploy new code (no user-visible change yet — new tables don't exist).
2. Run `alembic upgrade head` — creates tables and seeds initial prompt/config rows.
3. App now loads prompts from DB (active version = seeded from current `.md` files). Behavior is identical to pre-migration.
4. Admins can begin managing templates via the new API endpoints.

**Rollback:** Run `alembic downgrade -1` — drops new tables and column. App reverts to file-based prompt loading via the fallback path. No data loss to existing appointments, conversations, or users.

## Open Questions

- Should test conversations be automatically resolved (and the ephemeral agent discarded) after a configurable TTL, or only when the admin closes the browser? Currently they follow the standard idle-timeout logic.
- Should `MetaTemplateConfig` store a cached copy of the template `status` field (refreshed on each successful validation) so admins can see if a previously-approved template has been paused by Meta since last save?
