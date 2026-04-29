## ADDED Requirements

### Requirement: Blast endpoints allow staff to create, manage, and dispatch blasts
The system SHALL expose the following REST endpoints under `/blasts` requiring `require_staff` authentication:

- `POST /blasts` — create a blast (draft or immediate dispatch); returns 201 (draft) or 202 (dispatched)
- `PATCH /blasts/{id}` — update a draft blast; returns 200 or 409 if blast is not in `draft` status
- `POST /blasts/{id}/send` — dispatch a draft blast; returns 202 or 409 if blast is not in `draft` status
- `GET /blasts` — list blasts ordered by `created_at` desc; supports `?limit=50&status=draft`
- `GET /blasts/{id}` — get blast detail including recipients with analytics fields and summary stats
- `POST /blasts/media` — upload a media file; returns `media_url` and `media_id`; returns 503 if storage is not configured

#### Scenario: Create blast as draft returns 201
- **WHEN** `POST /blasts` is called with `draft=true`
- **THEN** the response is HTTP 201 with a `BlastOut` body containing `status=draft` and no DBOS workflow is enqueued

#### Scenario: Create blast for immediate dispatch returns 202
- **WHEN** `POST /blasts` is called with `draft=false` (default) and valid platform, message_type, recipient criteria
- **THEN** the response is HTTP 202 with a `BlastOut` body containing `status=pending` and the DBOS dispatch workflow is enqueued

#### Scenario: Update draft blast
- **WHEN** `PATCH /blasts/{id}` is called on a `draft` blast with updated `message_body`
- **THEN** the response is HTTP 200 with the updated `BlastOut`

#### Scenario: Update non-draft blast returns 409
- **WHEN** `PATCH /blasts/{id}` is called on a blast with `status=pending` or later
- **THEN** the response is HTTP 409 with an error message "Blast is not in draft status"

#### Scenario: Send draft dispatches and returns 202
- **WHEN** `POST /blasts/{id}/send` is called on a `draft` blast
- **THEN** the blast transitions to `pending`, DBOS dispatch workflow is enqueued, response is HTTP 202 with updated `BlastOut`

#### Scenario: Send non-draft blast returns 409
- **WHEN** `POST /blasts/{id}/send` is called on a blast with `status=pending` or later
- **THEN** the response is HTTP 409

#### Scenario: List all blasts
- **WHEN** `GET /blasts` is called
- **THEN** the response is HTTP 200 with a list of `BlastOut` objects ordered by `created_at` desc, including drafts and sent blasts

#### Scenario: List blasts filtered by status
- **WHEN** `GET /blasts?status=draft` is called
- **THEN** the response contains only blasts with `status=draft`

#### Scenario: Blast detail includes recipients and analytics summary
- **WHEN** `GET /blasts/{id}` is called for an existing blast
- **THEN** the response includes `blast`, `recipients` array (each with `meta_message_id`, `delivery_status`, `delivered_at`, `read_at`, `status`, `source`, `error`, `sent_at`), and `analytics` object (`sent_count`, `delivered_count`, `read_count`, `failed_count`, `skipped_count`, `delivered_pct`, `read_pct`)

#### Scenario: Unknown blast returns 404
- **WHEN** `GET /blasts/{id}` is called with a non-existent id
- **THEN** the response is HTTP 404

#### Scenario: Media upload returns media_url and media_id
- **WHEN** `POST /blasts/media` is called with a valid multipart image file
- **THEN** the response is HTTP 200 with `MediaUploadOut` containing `media_url` (S3/GCS URL) and `media_id` (Meta media API ID)

#### Scenario: Media upload returns 503 when storage is not configured
- **WHEN** `POST /blasts/media` is called and `settings.storage` is `None`
- **THEN** the response is HTTP 503 with error "Storage not configured"

### Requirement: Customer opt-out endpoints allow staff to manage per-platform blast opt-outs
The system SHALL expose the following endpoints under `/customers` requiring `require_staff` authentication:

- `POST /customers/{id}/opt-out` — manually mark a customer as opted out for a given platform; body: `{"platform": "whatsapp"}`; returns 204
- `DELETE /customers/{id}/opt-out` — clear a customer's opt-out for a given platform; query: `?platform=whatsapp`; returns 204 or 404 if opt-out does not exist

#### Scenario: Manually opt out a customer
- **WHEN** `POST /customers/{id}/opt-out` is called with `{"platform": "whatsapp"}`
- **THEN** an opt-out record is created and the response is HTTP 204

#### Scenario: Clear opt-out
- **WHEN** `DELETE /customers/{id}/opt-out?platform=whatsapp` is called and an opt-out exists
- **THEN** the opt-out record is deleted and the response is HTTP 204

#### Scenario: Clear non-existent opt-out
- **WHEN** `DELETE /customers/{id}/opt-out?platform=whatsapp` is called and no opt-out exists for that platform
- **THEN** the response is HTTP 404
