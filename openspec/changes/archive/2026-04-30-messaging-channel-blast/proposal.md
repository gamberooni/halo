## Why

Staff currently have no way to reach multiple customers at once. Every notification (promotional, operational, follow-up) requires manually sending individual messages. With Meta integration in place, the business already has customers reachable on WhatsApp, Messenger, and Instagram — a blast feature turns that infrastructure into a broadcast tool without any new external services.

## What Changes

- Add a **Blasts** section to the admin dashboard where staff can compose, save drafts, preview, and send messages to a filtered or freeform list of customers
- Add `POST /blasts` endpoint (with optional `draft` flag to save without sending), `PATCH /blasts/{id}` (edit drafts), `POST /blasts/{id}/send` (dispatch a saved draft), `GET /blasts`, `GET /blasts/{id}`
- Add `POST /blasts/media` for uploading media files (image, video, document) — stored in S3/GCS then registered with the Meta media API
- Support three recipient selection modes: **filter-based** (e.g. all customers with a WhatsApp conversation, or all who booked service X in the last 30 days), **freeform list** (staff picks specific customers by name/phone), and **combined** (filter + manual additions/removals)
- Support all three Meta platforms: **WhatsApp** (approved template messages only, required by Meta), **Messenger** (free-form text within 24h window, or template outside), **Instagram** (same rules as Messenger)
- Support rich media message types: **image with caption**, **video**, **document/PDF**, **WhatsApp image templates** (media header), **interactive messages** (quick-reply and CTA buttons), and **Messenger/Instagram carousels**
- Add **per-platform opt-out management**: inbound "STOP"/"Unsubscribe" keywords trigger opt-out; opted-out customers are automatically excluded from blasts with `skipped` status; admin can view and manually clear opt-outs per platform
- Add **engagement analytics**: outbound message IDs are stored on `BlastRecipient`; webhook `status: delivered` and `status: read` events update per-recipient delivery and read status; blast detail view shows delivery and read rates as summary stats
- Delivery is durable via **DBOS workflows** — each send is a durable step checkpointed in Postgres; process restarts resume from the last incomplete recipient, eliminating stuck `pending` records
- Expose Meta platform **rate limits as configurable settings** on `MetaSettings`; dispatch loop derives sleep interval from `blast_messages_per_second`
- Add a `Blast` domain model and `BlastDAO` for persistence; add `BlastOptOut` model and `OptOutDAO`
- Add `BlastRecipient` child records tracking per-customer delivery status (`pending`, `sent`, `failed`, `skipped`)
- Add a `blast_opt_outs` table, expand `blasts` (add `draft` status, rich media fields) and `blast_recipients` (add `meta_message_id`, `delivery_status`, `delivered_at`, `read_at`) tables via Alembic migration

## Capabilities

### New Capabilities

- `messaging-blast`: Staff-initiated bulk messaging to a filtered or freeform customer list across WhatsApp, Messenger, and Instagram. Covers the Blast domain model, DAO, service, API endpoints, durable delivery via DBOS, draft management, and recipient status tracking.
- `blast-opt-out`: Per-platform opt-out management. Inbound keyword detection in the Meta webhook, `blast_opt_outs` table, exclusion during recipient resolution, opt-out badge in admin UI, manual clear by admin.
- `blast-analytics`: Engagement tracking via Meta message ID correlation. Stores `meta_message_id` on successful sends; webhook `delivered`/`read` status events update `BlastRecipient` delivery fields. Delivery and read rates shown in blast detail view.
- `blast-rich-media`: Rich media message composition and delivery. Covers image, video, document, WhatsApp image templates, interactive button messages, and Messenger/Instagram carousels. Media upload flow via S3/GCS → Meta media API.
- `blast-settings`: Rate limit and storage configuration. `MetaSettings` gains `blast_messages_per_second` and platform burst limit fields. New `StorageSettings` section for S3/GCS credentials and bucket name.

### Modified Capabilities

- `http-api`: Add `POST /blasts`, `PATCH /blasts/{id}`, `POST /blasts/{id}/send`, `GET /blasts`, `GET /blasts/{id}`, `POST /blasts/media` endpoints under staff authentication.
- `admin-dashboard`: Add Blasts page with Drafts and History tabs, recipient builder (filter + freeform with opt-out badges), rich media composer (file upload, button builder, carousel builder), platform selector, and delivery analytics in the blast detail view.
- `meta-webhook`: `MetaClient` gains rich media send methods (`send_image`, `send_video`, `send_document`, `send_interactive`, `send_carousel`) and `upload_media()`. Webhook handler gains opt-out keyword detection and `status: delivered/read` event processing.

## Impact

- **New files**: `src/booking_agent/domain/blasts/` (models, dao, service, _dispatch), `src/booking_agent/api/routes/blasts.py`, `src/booking_agent/api/models/blasts.py`, `src/booking_agent/integrations/storage/` (S3/GCS client)
- **Modified**: `src/booking_agent/integrations/meta/client.py` — rich media send methods, `upload_media()`
- **Modified**: `src/booking_agent/integrations/meta/webhook.py` — opt-out keyword detection, `delivered`/`read` status events
- **Modified**: `src/booking_agent/integrations/meta/settings.py` — rate limit fields
- **Modified**: `src/booking_agent/settings.py` — `StorageSettings` section
- **Modified**: `src/booking_agent/api/app.py` — register blasts router
- **Frontend**: New `BlastsPage.tsx` with Drafts/History tabs, rich media composer, recipient builder with opt-out badges, blast detail analytics view
- **Database**: Alembic migration for `blasts` (expanded), `blast_recipients` (expanded), and `blast_opt_outs` tables
