## 1. Database Migration

- [x] 1.1 Create Alembic migration: add `blasts` table (`id`, `platform`, `message_type`, `message_body`, `template_name`, `template_variables` JSONB, `media_url`, `media_id`, `buttons` JSONB, `cards` JSONB, `filter_criteria` JSONB, `status` (includes `draft`), `recipient_count`, `sent_count`, `failed_count`, `skipped_count`, `created_by`, `created_at`, `updated_at`)
- [x] 1.2 In same migration: add `blast_recipients` table (`id`, `blast_id` FK CASCADE, `customer_id` FK SET NULL, `platform_conversation_id`, `source`, `status` (includes `skipped`), `error`, `sent_at`, `meta_message_id`, `delivery_status`, `delivered_at`, `read_at`, `created_at`)
- [x] 1.3 In same migration: add `blast_opt_outs` table (`id`, `customer_id` FK CASCADE, `platform`, `opted_out_at`, `created_at`); add unique constraint on `(customer_id, platform)`
- [x] 1.4 Run `uv run alembic upgrade head` and verify migration applies cleanly

## 2. Backend: Settings

- [x] 2.1 Add rate limit fields to `MetaSettings` in `src/booking_agent/integrations/meta/settings.py`: `blast_messages_per_second: float = 20.0`, `whatsapp_burst_limit: int = 80`, `messenger_burst_limit: int = 200`, `instagram_burst_limit: int = 200`, `whatsapp_template_daily_limit: int = 1000`
- [x] 2.2 Create `src/booking_agent/integrations/storage/` package with `settings.py` defining `StorageSettings(BaseModel)`: `provider: Literal["s3", "gcs"]`, `bucket: str`, `region: str | None`, `access_key_id: str | None`, `secret_access_key: str | None`, `credentials_json: str | None` (for GCS service account), `public_base_url: str`
- [x] 2.3 Add `storage: StorageSettings | None = None` to root `Settings` in `src/booking_agent/settings.py`
- [x] 2.4 Create `src/booking_agent/integrations/storage/client.py` with `StorageClient` dataclass wrapping `aioboto3` (S3) or `google-cloud-storage` (GCS): `upload_file(key, data, content_type) -> str` (returns public URL)

## 3. Backend: Domain Models

- [x] 3.1 Create `src/booking_agent/domain/blasts/__init__.py` (empty)
- [x] 3.2 Create `src/booking_agent/domain/blasts/models.py` with:
  - `BlastStatus` enum (`draft`, `pending`, `sending`, `complete`, `failed`)
  - `RecipientStatus` enum (`pending`, `sent`, `failed`, `skipped`)
  - `DeliveryStatus` enum (`pending`, `delivered`, `read`)
  - `Blast` BaseModel with all fields (including `media_url`, `media_id`, `buttons`, `cards`, `skipped_count`) and `new()` classmethod
  - `BlastRecipient` BaseModel with all fields (including `meta_message_id`, `delivery_status`, `delivered_at`, `read_at`) and `new()` classmethod
  - `BlastOptOut` BaseModel with fields `id`, `customer_id`, `platform`, `opted_out_at`, `created_at` and `new()` classmethod
- [x] 3.3 Add `BlastRow`, `BlastRecipientRow`, `BlastOptOutRow` SQLAlchemy ORM models to `src/booking_agent/infrastructure/orm.py`

## 4. Backend: DAO

- [x] 4.1 Create `src/booking_agent/domain/blasts/dao.py` with `BlastDAO`: `create()`, `get_by_id()`, `list_all(limit, status_filter)`, `update_counts(blast_id, sent_count, failed_count, skipped_count, status)`, `update_blast(blast_id, **fields)` (for draft edits), `update_status(blast_id, status)`
- [x] 4.2 Add `BlastRecipientDAO` to same file: `bulk_create(recipients)`, `list_by_blast(blast_id)`, `update_status(recipient_id, status, error, sent_at)`, `update_delivery(recipient_id, delivery_status, delivered_at, read_at)`, `get_by_meta_message_id(meta_message_id) -> BlastRecipient | None`
- [x] 4.3 Add `OptOutDAO` to same file: `create(opt_out) -> BlastOptOut`, `get(customer_id, platform) -> BlastOptOut | None`, `list_by_customer(customer_id) -> list[BlastOptOut]`, `delete(customer_id, platform) -> bool`
- [x] 4.4 Verify `bulk_create` inserts all rows in a single transaction

## 5. Backend: Filter Resolution and Draft Management in BlastService

- [x] 5.1 Create `src/booking_agent/domain/blasts/service.py` with `BlastService` dataclass
- [x] 5.2 Implement `create_blast(platform, message_type, ..., draft: bool = False) -> Blast`:
  - Resolve filter recipients: join `conversations` on `customer_id` where `conversations.platform = platform`; apply optional `service_id` (via appointments join); apply optional `booked_after` / `booked_before`
  - Exclude customers with an active opt-out for the given platform (`OptOutDAO.get()`)
  - Merge filter results + `manual_customer_ids`, deduplicate by `customer_id` (`source=filter` wins over `source=manual`)
  - Validate each resolved customer has a `platform_conversation_id` — collect exclusion warnings
  - Create `Blast` with `status=draft` (if `draft=True`) or `status=pending`
  - Bulk-insert `BlastRecipient` rows; opted-out customers get `status=skipped, error="opted_out"`
  - Return persisted `Blast` and any exclusion warnings
- [x] 5.3 Implement `update_draft(blast_id, **fields) -> Blast`: validate blast is `draft`, call `BlastDAO.update_blast()`, re-resolve recipients if filter criteria or manual list changed, return updated blast
- [x] 5.4 Implement `send_draft(blast_id) -> Blast`: validate blast is `draft`, transition to `pending`, return blast (caller enqueues DBOS workflow)

## 6. Backend: Dispatch via DBOS

- [x] 6.1 Add `dbos` to `pyproject.toml` production dependencies
- [x] 6.2 Create `src/booking_agent/domain/blasts/_dispatch.py` with DBOS workflow and steps:
  ```python
  @DBOS.workflow()
  async def dispatch_blast_workflow(blast_id: str) -> None: ...

  @DBOS.step()
  async def _send_recipient_step(recipient_id: str, blast_id: str, ...) -> None: ...
  ```
- [x] 6.3 Workflow body: set `blast.status = sending`; iterate recipients; call `_send_recipient_step` per recipient; sleep `1.0 / settings.meta.blast_messages_per_second` between steps; after all recipients call `BlastDAO.update_counts(status=complete)`
- [x] 6.4 Step body: call `MetaClient.send_blast_message()`; on success store `meta_message_id`, update recipient `status=sent`; on `MetaClientError` update `status=failed, error=str(e)`
- [x] 6.5 Initialize DBOS in the FastAPI lifespan in `app.py` (after DB engine creation)

## 7. Backend: MetaClient — Rich Media and Blast Helper

- [x] 7.1 Add `send_image(platform, recipient_id, media_url_or_id, caption, token, phone_number_id)` to `MetaClient`
- [x] 7.2 Add `send_video(platform, recipient_id, media_url_or_id, caption, token, phone_number_id)` to `MetaClient`
- [x] 7.3 Add `send_document(platform, recipient_id, media_url_or_id, filename, token, phone_number_id)` to `MetaClient`
- [x] 7.4 Add `send_interactive(platform, recipient_id, body_text, buttons, token, phone_number_id)` to `MetaClient` — WhatsApp uses `interactive` type with `button` actions; Messenger/Instagram use `quick_replies` template
- [x] 7.5 Add `send_carousel(platform, recipient_id, cards, token)` to `MetaClient` — Messenger/Instagram only; raise `MetaClientError` if called for WhatsApp
- [x] 7.6 Add `send_template_media(phone_number_id, to, template_name, language_code, media_id, body_variables, token)` to `MetaClient` — WhatsApp template with `header` component of type `image`
- [x] 7.7 Add `upload_media(platform, file_bytes, content_type, token, phone_number_id)` to `MetaClient` — calls Meta media upload API (`/media`), returns `media_id`
- [x] 7.8 Update `send_blast_message(platform, recipient_id, message_type, message_body, template_name, template_variables, media_url, media_id, buttons, cards, token, phone_number_id)` to dispatch to the appropriate send method based on `message_type`
- [x] 7.9 All new methods raise `MetaClientError` on non-2xx — no internal suppression

## 8. Backend: Opt-Out Webhook Handler

- [x] 8.1 In `integrations/meta/webhook.py`, add `_check_opt_out_keyword(text: str) -> bool` helper — returns `True` if text matches "STOP", "Unsubscribe", "Berhenti", "Opt out" (case-insensitive, stripped)
- [x] 8.2 In the inbound message handler, after persisting the message, call `_check_opt_out_keyword(message_body)`; if True, call `OptOutDAO.create()` for the message's platform and emit a confirmation reply ("You have been unsubscribed from broadcast messages on this channel. Reply START to re-subscribe.")
- [x] 8.3 Add `_check_resubscribe_keyword(text: str) -> bool` helper — matches "START", "Subscribe", "Langgan" (case-insensitive); on match, call `OptOutDAO.delete()` and reply with confirmation

## 9. Backend: Analytics Webhook Handler

- [x] 9.1 In `integrations/meta/webhook.py`, add handler for `messages[].statuses[]` events
- [x] 9.2 Extract `message_id` and `status` (`delivered` or `read`) and `timestamp` from the event
- [x] 9.3 Call `BlastRecipientDAO.get_by_meta_message_id(message_id)`; if found, call `update_delivery(delivery_status, delivered_at or read_at)`
- [x] 9.4 If not found in blast recipients, treat as a standard conversation delivery receipt (no-op for now, log at DEBUG level)

## 10. Backend: API Models and Routes

- [x] 10.1 Create `src/booking_agent/api/models/blasts.py` with:
  - `BlastCreate` (platform, message_type, message_body, template_name, template_variables, media_url, media_id, buttons, cards, filter_criteria, manual_customer_ids, `draft: bool = False`)
  - `BlastUpdate` (all optional fields for draft editing)
  - `BlastOut` (all Blast fields)
  - `BlastRecipientOut` (all BlastRecipient fields including delivery analytics)
  - `BlastDetailOut` (blast + recipients + analytics summary: delivered_count, read_count, delivered_pct, read_pct)
  - `MediaUploadOut` (media_url, media_id, content_type)
- [x] 10.2 Create `src/booking_agent/api/routes/blasts.py`:
  - `POST /blasts` — call `BlastService.create_blast(draft=body.draft)`; if not draft, enqueue `dispatch_blast_workflow`; return 201 (draft) or 202 (dispatched) with `BlastOut`
  - `PATCH /blasts/{id}` — call `BlastService.update_draft()`; return 200 with `BlastOut`; 409 if blast is not draft
  - `POST /blasts/{id}/send` — call `BlastService.send_draft()`; enqueue `dispatch_blast_workflow`; return 202 with `BlastOut`; 409 if not draft
  - `GET /blasts` — call `BlastDAO.list_all(limit, status_filter)`; return list of `BlastOut`; supports `?limit=50&status=draft`
  - `GET /blasts/{id}` — call `BlastDAO.get_by_id()` + `BlastRecipientDAO.list_by_blast()`; return `BlastDetailOut`; 404 if not found
  - `POST /blasts/media` — accept multipart file upload; call `StorageClient.upload_file()`; call `MetaClient.upload_media()`; return `MediaUploadOut`; 503 if storage not configured
- [x] 10.3 Apply `require_staff` dependency on the blasts router
- [x] 10.4 Register blasts router in `src/booking_agent/api/app.py`
- [x] 10.5 Add `POST /customers/{id}/opt-out` (body: platform) — call `OptOutDAO.create()`; return 204
- [x] 10.6 Add `DELETE /customers/{id}/opt-out` (query: platform) — call `OptOutDAO.delete()`; return 204 or 404

## 11. Frontend: Blasts Page

- [x] 11.1 Create `frontend/src/pages/BlastsPage.tsx` with two tabs: **Drafts** and **History**
- [x] 11.2 **Compose panel** (accessible from both tabs via "New Blast" button):
  - Platform selector: radio/tab group for WhatsApp / Messenger / Instagram
  - Message type selector: tabs for Text / Template / Image / Video / Document / Interactive / Carousel; WhatsApp disables Text and Carousel; Carousel shows for Messenger/Instagram only
  - Message body textarea (shown for Text)
  - Template selector dropdown + variable inputs (shown for Template and template_media)
  - Media uploader: file picker → calls `POST /blasts/media` → shows preview + stored URL (shown for Image, Video, Document, template_media)
  - Interactive builder: body text input + button list (add/remove, label + type toggle URL/quick-reply)
  - Carousel builder: card list (add/remove), each card has image uploader, title, subtitle, up to 3 buttons
  - "Save as Draft" and "Send Now" buttons (disabled until platform + message + recipient are all set)
- [x] 11.3 **Recipient builder sub-panel**:
  - Filter section: platform-scoped customer count preview (debounced fetch), optional service dropdown, optional date range picker
  - Freeform section: customer name/phone search, add-to-list button, selected list with remove buttons; each customer row shows `preferred_channel` badge and an opt-out warning badge if opted out on the selected platform
  - Combined count preview: "N recipients (X opted out, will be skipped)"
- [x] 11.4 **Drafts tab**: table with columns Date, Platform, Message type, Recipients (estimated), Actions (Edit / Send / Delete); clicking Edit opens the Compose panel pre-filled with draft data
- [x] 11.5 **History tab**: table with columns Date, Platform, Message type, Recipients, Sent, Delivered, Read, Failed, Skipped, Status badge (colour-coded by BlastStatus); clicking a row opens the detail Sheet
- [x] 11.6 **Blast detail Sheet**: fetch `GET /blasts/{id}`; show analytics summary bar (Sent N / Delivered N (X%) / Read N (X%) / Failed N / Skipped N); show recipient table with columns Name, Platform ID, Source, Status, Delivery, Read, Error, Sent At; failed recipients shown with error message; skipped recipients show "opted out" reason
- [x] 11.7 **Send confirmation dialog**: "Send to N recipients on [Platform]?" with preview of message type and media thumbnail (if applicable); Confirm and Cancel buttons
- [x] 11.8 Add "Blasts" nav item to the sidebar (staff-visible)
- [x] 11.9 Show opt-out warning on customer detail page: list platforms where customer is opted out; "Clear opt-out" button per platform (calls `DELETE /customers/{id}/opt-out`)

## 12. Verification

- [ ] 12.1 Verify Alembic migration creates all three tables cleanly
- [ ] 12.2 Verify `POST /blasts` with `draft=false` returns 202 immediately and DBOS workflow is enqueued
- [ ] 12.3 Verify `POST /blasts` with `draft=true` returns 201 and blast has `status=draft`
- [ ] 12.4 Verify `PATCH /blasts/{id}` updates draft fields and returns 409 for non-draft blasts
- [ ] 12.5 Verify `POST /blasts/{id}/send` transitions draft to dispatching and returns 409 for non-draft
- [ ] 12.6 Verify filter-only blast resolves correct recipients for a given platform
- [ ] 12.7 Verify freeform-only blast sends to manually selected customers
- [ ] 12.8 Verify combined filter + freeform deduplicates overlapping customers
- [ ] 12.9 Verify opted-out customers are excluded from recipients with `status=skipped`
- [ ] 12.10 Verify inbound "STOP" keyword triggers opt-out and confirmation reply is sent
- [ ] 12.11 Verify inbound "START" keyword clears opt-out and re-subscribe reply is sent
- [ ] 12.12 Verify WhatsApp blast uses `send_whatsapp_template()` with correct components structure
- [ ] 12.13 Verify Messenger/Instagram blast uses `send_text()`
- [ ] 12.14 Verify image blast calls `send_image()` with correct `media_url` or `media_id`
- [ ] 12.15 Verify interactive blast calls `send_interactive()` with correct button payload
- [ ] 12.16 Verify carousel blast calls `send_carousel()` and raises error for WhatsApp
- [ ] 12.17 Verify failed recipient is recorded with error message and blast `failed_count` increments
- [ ] 12.18 Verify `GET /blasts/{id}` returns all recipients with correct status after dispatch
- [ ] 12.19 Verify DBOS workflow resumes correctly after simulated crash (recipients not re-sent)
- [ ] 12.20 Verify `delivered` webhook event updates `BlastRecipient.delivery_status` and `delivered_at`
- [ ] 12.21 Verify `read` webhook event updates `BlastRecipient.delivery_status` to `read` and `read_at`
- [ ] 12.22 Verify `POST /blasts/media` uploads file and returns `media_url` + `media_id`
- [ ] 12.23 Verify `POST /blasts/media` returns 503 when storage is not configured
- [ ] 12.24 Verify dispatch sleep interval is derived from `settings.meta.blast_messages_per_second`
- [ ] 12.25 Verify WhatsApp platform selection disables Text and Carousel in the UI
- [ ] 12.26 Verify opt-out badge appears on recipient rows in the freeform picker
- [ ] 12.27 Verify blast detail Sheet shows correct delivered/read percentages
- [ ] 12.28 Verify `GET /blasts?status=draft` returns only draft blasts
