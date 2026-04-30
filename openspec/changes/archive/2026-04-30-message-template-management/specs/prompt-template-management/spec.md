## ADDED Requirements

### Requirement: Admin can create a new versioned prompt draft
The system SHALL allow admins to create a new draft version of a named prompt (`system`, `dry_run`, or `summarisation`) via `POST /admin/templates/prompts`. Each submission SHALL be stored as a new immutable row in `prompt_templates` with an auto-incremented `version` number scoped to that prompt `name`. A newly created version SHALL have `is_active=False` by default and SHALL NOT affect live agent behavior until explicitly activated.

#### Scenario: Draft created without affecting live agent
- **WHEN** an admin POSTs a new version of the `system` prompt
- **THEN** the row is stored with `is_active=False`, the version number is one higher than the previous maximum for that name, and the live agent continues using the previously active version

#### Scenario: Version numbers are scoped per prompt name
- **WHEN** a `system` prompt is at version 3 and an admin creates a new `dry_run` prompt
- **THEN** the new `dry_run` row is assigned version 1 (or the next in its own sequence), independent of the `system` version counter

### Requirement: Admin can activate a prompt version
The system SHALL allow admins to activate a specific prompt version via `PUT /admin/templates/prompts/{id}/activate`. Activating a version SHALL atomically deactivate all other versions of the same prompt name and set `is_active=True` on the target. The in-process prompt cache (`app.state.prompt_cache`) SHALL be invalidated for that prompt name immediately after the DB write, so the next agent turn picks up the new content.

#### Scenario: Activation deactivates previous active version
- **WHEN** admin activates version 3 of the `system` prompt while version 2 is active
- **THEN** version 2 has `is_active=False` and version 3 has `is_active=True`; no other versions are affected

#### Scenario: Cache invalidated on activate
- **WHEN** admin activates a new prompt version
- **THEN** the entry for that prompt name is removed from `app.state.prompt_cache` so the next load re-queries the DB

#### Scenario: Activating non-existent version returns 404
- **WHEN** admin sends `PUT /admin/templates/prompts/nonexistent-id/activate`
- **THEN** the system returns HTTP 404

### Requirement: Admin can list all prompt versions
The system SHALL expose `GET /admin/templates/prompts` returning all prompt template rows grouped by name, with fields: `id`, `name`, `version`, `is_active`, `content`, `created_at`, `created_by`. This enables admins to see the full version history, identify which version is currently live, and retrieve content for diff comparisons.

#### Scenario: All versions returned including inactive
- **WHEN** admin calls `GET /admin/templates/prompts`
- **THEN** the response includes all versions for all prompt names, including those with `is_active=False`, each with their full `content` field

### Requirement: Admin can retrieve the currently active prompt for a name
The system SHALL expose `GET /admin/templates/prompts/{name}/active` returning the single active version for a given prompt name. If no active version exists (e.g. before seeding), the system SHALL return HTTP 404.

#### Scenario: Active version returned
- **WHEN** admin calls `GET /admin/templates/prompts/system/active`
- **THEN** the response contains the active `system` prompt row

#### Scenario: Missing active version returns 404
- **WHEN** no active version exists for a prompt name
- **THEN** the endpoint returns HTTP 404

### Requirement: Admin can start a test conversation against a draft prompt
The system SHALL expose `POST /admin/templates/prompts/{id}/test-conversation`. This endpoint SHALL create a new `Conversation` record with `platform=web`, `status=active`, and `test_prompt_id` set to the given prompt template `id`. It SHALL return `{ "conversation_id": "<id>" }`. The conversation SHALL function identically to a normal web chat conversation but use the draft prompt for its agent invocations.

#### Scenario: Test conversation created for draft
- **WHEN** admin POSTs to `/admin/templates/prompts/{draft_id}/test-conversation` with a valid `customer_id`
- **THEN** a new conversation row is created with `test_prompt_id = draft_id` and the response contains its `conversation_id`

#### Scenario: Test conversation uses draft prompt, not active prompt
- **WHEN** admin connects to the test conversation via WebSocket and sends a message
- **THEN** the agent responds using the draft prompt content, not the currently active `system` prompt

#### Scenario: Non-existent prompt returns 404
- **WHEN** admin POSTs to `/admin/templates/prompts/bad-id/test-conversation`
- **THEN** the system returns HTTP 404

### Requirement: Test conversations are excluded from default conversation list
The system SHALL exclude conversations where `test_prompt_id IS NOT NULL` from `GET /chat/conversations` unless the caller passes `?include_test=true`. This prevents test sessions from appearing in the staff conversation queue.

#### Scenario: Test conversation absent from default list
- **WHEN** admin calls `GET /chat/conversations` without query params
- **THEN** conversations with a non-null `test_prompt_id` are not included in the response

#### Scenario: Test conversation visible when explicitly requested
- **WHEN** admin calls `GET /chat/conversations?include_test=true`
- **THEN** conversations with a non-null `test_prompt_id` are included in the response

### Requirement: All prompt management endpoints require admin role
Every endpoint under `/admin/templates/prompts` SHALL return HTTP 403 for any authenticated user whose `role` is not `admin`, and HTTP 401 for unauthenticated requests.

#### Scenario: Staff user blocked from prompt endpoints
- **WHEN** a user with `role=staff` calls any `/admin/templates/prompts` endpoint
- **THEN** the system returns HTTP 403

#### Scenario: Unauthenticated request rejected
- **WHEN** a request to any `/admin/templates/prompts` endpoint carries no JWT
- **THEN** the system returns HTTP 401

### Requirement: Prompt editor exposes supported interpolation variables
The system SHALL expose `GET /admin/templates/prompts/variables` returning the list of variable names that are interpolated into prompt content at agent construction time, with a description of each. This enables the editor UI to offer a variable picker. The supported variables are: `shop_name`, `today_date`, `timezone`.

#### Scenario: Variables endpoint returns all interpolation tokens
- **WHEN** admin calls `GET /admin/templates/prompts/variables`
- **THEN** the response lists `shop_name`, `today_date`, and `timezone`, each with a human-readable description of what the value represents at runtime

### Requirement: Prompt list response includes token count estimate
Each prompt template row returned by `GET /admin/templates/prompts` and `GET /admin/templates/prompts/{name}/active` SHALL include a `token_count_estimate: int` field computed server-side as an approximation of the number of LLM tokens the content will consume. The estimate SHALL use a word-based heuristic (`ceil(word_count * 1.3)`) and is advisory only — it assists the editor UI in showing a live token budget indicator without requiring a client-side tokenizer.

#### Scenario: Token count returned with prompt content
- **WHEN** admin fetches any prompt version
- **THEN** the response includes `token_count_estimate` as a non-negative integer alongside the `content` field

#### Scenario: Empty content returns zero token count
- **WHEN** a prompt version has empty `content`
- **THEN** `token_count_estimate` is `0`

### Requirement: Active prompt version includes previous version reference for diff
`GET /admin/templates/prompts/{name}/active` SHALL include a `previous_version` field in its response. If a prior version exists (version number = current version − 1), `previous_version` SHALL contain that version's `id`, `version`, and `content`. If no prior version exists, `previous_version` SHALL be `null`. This enables the editor UI to render a diff between the active version and its immediate predecessor without a second API call.

#### Scenario: Active version with predecessor includes previous_version
- **WHEN** admin fetches the active `system` prompt and version 2 is active while version 1 exists
- **THEN** the response includes `previous_version` with version 1's `id`, `version`, and `content`

#### Scenario: Active version with no predecessor returns null previous_version
- **WHEN** admin fetches the active prompt and it is version 1 with no earlier version
- **THEN** `previous_version` is `null` in the response
