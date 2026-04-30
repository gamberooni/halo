## Context

The Meta integration (in `2026-04-29-meta-business-suite-integration`) gives the app a `MetaClient` capable of sending text and template messages to individual customers on WhatsApp, Messenger, and Instagram. The `customers` table already has `platform_conversation_id` stored per conversation, and the `conversations` table tracks which platform each customer is on. There is no bulk messaging capability today — every outbound message is triggered by an individual booking event or a staff reply.

Staff need a way to reach a group of customers at once: a flash promotion, a schedule change notice, or a follow-up campaign. All the infrastructure (MetaClient, customer-platform mapping, template system) is already in place; this change adds the orchestration layer on top.

## Goals / Non-Goals

**Goals:**
- Staff can compose a blast (message + platform + recipient list), save it as a draft, and send it when ready
- Recipients can be selected by filter (by platform, by service booked, by date range, by active status) or by freeform customer pick, or both combined
- WhatsApp blasts use approved templates; Messenger/Instagram blasts use free-form text (within 24h window) or templates (outside it)
- Rich media blasts: image, video, document, WhatsApp image templates, interactive button messages, Messenger/Instagram carousels
- Opted-out customers are automatically excluded from blasts per platform; inbound "STOP" keywords trigger opt-out
- Each recipient's delivery status is tracked independently (`pending` → `sent` / `failed` / `skipped`)
- Blast delivery is durable via DBOS workflows — crashes do not leave recipients permanently stuck as `pending`
- Engagement analytics: delivery and read receipts correlated back to individual blast recipients via stored `meta_message_id`
- Meta rate limits are configurable via settings; dispatch loop respects `blast_messages_per_second`
- Staff can view blast history, drafts, and per-recipient status including delivery/read analytics

**Non-Goals:**
- Scheduling blasts for a future time (send-now only; DBOS enables this in a future iteration)
- Email channel (Meta platforms only)
- Link click tracking (requires external redirect infrastructure)
- Open rate tracking (not available from Meta APIs)

## Decisions

### 1. Blast persisted before dispatch; DBOS workflow provides durable delivery

**Choice**: On `POST /blasts` (without `draft=true`), the `Blast` and all `BlastRecipient` rows are inserted with `status=pending` synchronously, then a DBOS workflow `dispatch_blast_workflow(blast_id)` is enqueued. Each send to an individual recipient is a `@DBOS.step()` — checkpointed in Postgres. If the process crashes mid-dispatch, DBOS resumes from the last incomplete step on restart. The route returns 202 Accepted with the blast ID immediately.

**Rationale**: The original `asyncio.create_task` design had a known risk: recipients that were `pending` when the server crashed would remain `pending` forever, with no recovery path. DBOS eliminates this entirely with no new infrastructure — it uses the existing Postgres database for workflow state. Per-step durability also naturally enables future scheduled-send support (`DBOS.send_after()`).

**Alternatives considered**:
- `asyncio.create_task` (original design) — simple but not crash-safe. Recipients stuck as `pending` after a crash require manual admin intervention. Rejected in favour of DBOS.
- Celery/RQ task queue — adds Redis and worker infrastructure for what is essentially a single-process app. Rejected as over-engineering.
- Fire-and-forget without persistence — loses delivery visibility. Rejected.

### 2. Draft status: save now, send later

**Choice**: `BlastStatus` gains a `draft` value. `POST /blasts` accepts a `draft: bool = False` body field. When `draft=True`, the blast is persisted with `status=draft` and no DBOS workflow is enqueued. `PATCH /blasts/{id}` allows editing any field of a `draft` blast (message, recipients, template variables, platform). `POST /blasts/{id}/send` transitions a `draft` blast to `pending` and enqueues the DBOS dispatch workflow. Attempting to edit or re-draft a non-`draft` blast returns 409.

**Rationale**: Staff frequently need to prepare a blast in advance, verify the recipient count and message preview, and confirm before sending. Persisting drafts server-side (rather than in browser localStorage) means multiple staff members can collaborate on a draft, and it survives browser refreshes. The management page exposes a Drafts tab separate from the sent History tab.

### 3. Recipient deduplication at blast creation time

**Choice**: When building the recipient list (filter + freeform combined), duplicates are removed by `customer_id` before inserting `BlastRecipient` rows. If a customer appears in both the filter result and the freeform list, they receive one message. `source` is set to `filter` when the customer came from the filter query and `manual` when hand-picked (if both, `filter` wins).

**Rationale**: Sending the same customer two copies of the same blast is poor UX and risks Meta rate limits. Deduplication at creation time is cheaper than at send time.

### 4. Platform selection scopes the recipient list

**Choice**: The blast payload includes `platform: Platform` (one of `WHATSAPP`, `MESSENGER`, `INSTAGRAM`). The filter query is automatically scoped to only customers who have a conversation on that platform (`conversations.platform = <platform>`). Staff cannot send a cross-platform blast in a single operation — they create separate blasts per platform.

**Rationale**: Message format differs per platform (template vs. free-form, interactive vs. carousel), and the access token differs per page/number. Mixing platforms in one blast would require per-recipient routing logic and make the UI harder to reason about. Separate blasts per platform is simpler and more transparent.

**Alternatives considered**:
- Multi-platform blast with per-recipient routing — adds complexity in both backend dispatch and frontend composition. Deferred.

### 5. WhatsApp always uses templates; Messenger/Instagram use free-form with template fallback

**Choice**:
- `WHATSAPP` blasts: `message_type` must be `template` or a rich media type with a template header. Staff selects a template name and provides variable values. The backend validates that `settings.meta.page_access_tokens` can reach all recipients.
- `MESSENGER` / `INSTAGRAM` blasts: `message_type` can be `text`, `image`, `video`, `document`, `interactive`, or `carousel`. For `text`, free-form is attempted first; if the Graph API returns a 24h-window error (code 230), the send is marked `failed` with reason `outside_window`. Staff can then re-send as a template blast.

**Rationale**: WhatsApp's policy strictly requires templates for proactive outreach. Messenger/Instagram allow free-form and rich media within the 24h window but not outside. Making this the backend's responsibility (not the staff's) avoids accidental policy violations.

### 6. Rich media message types

**Choice**: `message_type` is expanded from `Literal["text", "template"]` to `Literal["text", "template", "image", "video", "document", "template_media", "interactive", "carousel"]`. New fields on `Blast`: `media_url: str | None`, `media_id: str | None` (Meta media ID after upload), `buttons: list[dict] | None`, `cards: list[dict] | None`.

Platform applicability:
- `text` — Messenger, Instagram (within 24h window)
- `template` — all platforms (required for WhatsApp proactive)
- `image` / `video` / `document` — all platforms; WhatsApp sends as attachment, Messenger/Instagram as `attachment` type
- `template_media` — WhatsApp only; template with `header` component of type `image`; requires a `media_id` from the WhatsApp media upload API
- `interactive` — all platforms; WhatsApp uses `interactive` message type with `button` or `cta_url` actions; Messenger/Instagram use `quick_replies` or `buttons` templates
- `carousel` — Messenger and Instagram only; WhatsApp does not support carousel natively

**Media upload flow**: Staff uploads file in the compose UI → `POST /blasts/media` → backend uploads to S3/GCS (stores persistent URL) → backend calls Meta media upload API to get a `media_id` → response contains both `media_url` and `media_id` → staff's blast draft stores both.

**Rationale**: Rich media is essential for promotional blasts (product images, video previews, PDF menus). Separating media upload from blast creation (rather than embedding base64 in the blast payload) keeps blast records small and reusable across platforms.

### 7. Media stored in S3/GCS, registered with Meta media API

**Choice**: Uploaded media files are stored in a configured S3 or GCS bucket before being registered with Meta. The `StorageSettings` section in `settings.py` holds credentials and bucket name. The stored S3/GCS URL is the canonical source; the `media_id` returned by Meta is stored on the `Blast` record and used in send calls.

**Rationale**: Meta `media_id`s are ephemeral and platform-specific. Storing the original file in S3/GCS enables: (a) reuse of the same media in multiple blasts without re-uploading, (b) a fallback URL if the Meta media_id expires, (c) portability across Messenger/WhatsApp which have separate media APIs. A `media_url` (publicly accessible) can also be passed directly to Messenger/Instagram attachment APIs without pre-registration.

### 8. Per-platform opt-out management

**Choice**: New `blast_opt_outs` table with columns `(id, customer_id, platform, opted_out_at, created_at)`, unique on `(customer_id, platform)`. Opt-out is triggered in two ways: (a) inbound webhook message matching "STOP", "Unsubscribe", "Berhenti", or "Opt out" (case-insensitive, any platform) — webhook handler inserts an opt-out row; (b) admin manually marks a customer as opted-out via `POST /customers/{id}/opt-out` (platform param).

During `BlastService.create_blast()`, opted-out customers are excluded from the recipient list. Excluded customers are represented as `BlastRecipient` rows with `status=skipped` and `error="opted_out"` — this preserves the audit trail. The opt-out can be cleared by admin via `DELETE /customers/{id}/opt-out` (e.g. if a customer re-consents verbally).

**Rationale**: Per-platform opt-out is more precise than global opt-out and aligns with Meta's policy model: a customer may opt out of WhatsApp proactive messages but still want Messenger replies. Platform-scoped opt-outs prevent accidental silencing across all channels.

### 9. Engagement analytics via Meta message ID correlation

**Choice**: When `MetaClient` successfully sends a message, the Graph API response includes a `message_id`. This is stored as `meta_message_id` on the `BlastRecipient` row immediately after send. New `BlastRecipient` fields: `meta_message_id: str | None`, `delivery_status: Literal["pending", "delivered", "read"] | None`, `delivered_at: datetime | None`, `read_at: datetime | None`.

The Meta webhook handler, on receiving a `messages[].statuses[]` event with `status: delivered` or `status: read`, looks up the `BlastRecipient` by `meta_message_id` (if it exists) and updates the appropriate field. Standard conversation messages are unaffected — only `BlastRecipient` records are updated via this path.

The blast detail Sheet shows: sent count, delivered count (and %), read count (and %) as summary stats above the recipient table.

**Rationale**: Delivery and read receipts from Meta are reliable for WhatsApp (always sent) and available for Messenger/Instagram (when user allows). Storing `meta_message_id` at send time and correlating webhook events is the only way to attribute platform-level delivery signals to individual blast recipients. This is achievable without external infrastructure — everything goes through the existing webhook endpoint and Postgres.

### 10. Filter criteria stored as JSON on the Blast record

**Choice**: The `blasts` table has a `filter_criteria: JSONB` column storing the filter as applied at creation time (e.g. `{"platform": "whatsapp", "service_id": "s1", "booked_after": "2026-01-01"}`). The freeform additions are stored as `BlastRecipient` rows with `source=manual`. Filter-derived recipients have `source=filter`.

**Rationale**: Storing the filter criteria lets staff see retrospectively what the selection logic was. It also enables future "re-run filter" functionality. The `source` field on `BlastRecipient` lets staff see which recipients were hand-picked vs. auto-included.

### 11. Blast domain lives in `src/booking_agent/domain/blasts/`

**Choice**: New package at `src/booking_agent/domain/blasts/` containing `models.py` (Blast, BlastRecipient, BlastOptOut domain models), `dao.py` (BlastDAO, BlastRecipientDAO, OptOutDAO), `service.py` (BlastService), and `_dispatch.py` (DBOS workflow + step functions). ORM models added to `infrastructure/orm.py`. Storage integration in `src/booking_agent/integrations/storage/client.py`.

**Rationale**: Follows existing domain package structure. `_dispatch.py` is prefixed with `_` to signal it is not a public API — it is only called from the service layer.

### 12. Rate limits as configurable settings; dispatch loop derives sleep from settings

**Choice**: `MetaSettings` gains:
```python
blast_messages_per_second: float = 20.0
whatsapp_burst_limit: int = 80        # informational upper bound from Meta docs
messenger_burst_limit: int = 200      # informational
instagram_burst_limit: int = 200      # informational
whatsapp_template_daily_limit: int = 1000  # per phone number; warn at compose time if recipient_count approaches
```
The dispatch loop calculates `sleep_interval = 1.0 / settings.meta.blast_messages_per_second` instead of using a hardcoded `0.05`. The `blast_messages_per_second` default of 20 is conservative relative to all Meta platform limits.

**Rationale**: Hardcoding `0.05` (20 msg/s) made the rate limit invisible to operators. Exposing it as a setting allows businesses with higher Meta tier limits to increase throughput without a code change. The burst limit fields are informational — they document the actual Meta API limits so operators know the ceiling.

## Risks / Trade-offs

- **[DBOS step failure after max retries]** → DBOS marks the step as permanently failed after configurable retries. The `BlastRecipient` will remain `pending`; the blast workflow will surface this in its completion state. Mitigation: blast detail view shows any unreached recipients; staff create a new blast targeting only failed/pending recipients.
- **[WhatsApp template not approved]** → Send fails per recipient with `failed` status and reason. Staff sees this in the blast detail. Mitigation: template validation at blast composition time (warn if template name is not in `settings.meta`).
- **[Messenger 24h window violations]** → Individual recipients outside the window get `failed` with reason `outside_window`. Mitigation: surfaced clearly in recipient status; staff can follow up with a template blast.
- **[Large recipient lists and DBOS step count]** → DBOS checkpoints each step in Postgres; 1000 recipients = 1000 checkpoint rows. This is acceptable but operators should be aware of DB write amplification for very large blasts.
- **[Meta media_id expiry]** → WhatsApp media_ids are valid for 30 days. If a draft blast is created with a media attachment and sent more than 30 days later, the media_id will be invalid. Mitigation: blast detail and send flow warn if `media_id` is older than 25 days; re-upload is triggered automatically if stale.
- **[S3/GCS not configured]** → `POST /blasts/media` returns 503 if `settings.storage` is not set. Rich media compose options are hidden in the UI when the storage integration is unconfigured.

## Resolved Questions

- **Failed recipient retry**: Staff create a new blast targeting only failed recipients, selected manually via the freeform recipient picker. The blast detail Sheet exposes each failed recipient's name, making it easy to copy them into a new blast. There is no server-side "retry blast" action — a new blast provides a clean audit trail and avoids re-sending to already-succeeded recipients.

- **preferred_channel in blast composition**: Blast composition always requires explicit platform selection. `preferred_channel` on the customer model is a display hint in the recipient list (e.g. show a badge indicating their preferred channel) but does not constrain or auto-select the blast platform. Staff decide which platform to target; `preferred_channel` informs that decision.

- **Opt-out scope**: Per-platform, not global. A customer can opt out of WhatsApp blasts but still be reachable on Messenger. This matches Meta's channel-by-channel policy model.

- **Draft blast editing**: Only `draft` status blasts are editable. Once a blast is in `pending` or later states, it is immutable. This preserves audit integrity — what was sent is a permanent record.
