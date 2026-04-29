## 1. Settings and Configuration

- [ ] 1.1 Create `src/booking_agent/integrations/__init__.py` (empty)
- [ ] 1.2 Create `src/booking_agent/integrations/meta/__init__.py` (empty)
- [ ] 1.3 Create `src/booking_agent/integrations/meta/settings.py` with `MetaSettings(BaseModel)`: `verify_token`, `app_secret`, `page_access_tokens: dict[str, str]`, `phone_number_ids: dict[str, str]`, `graph_api_version: str = "v21.0"`, template name fields, `template_language_code`, `reminder_hours_before`
- [ ] 1.4 Add `meta: MetaSettings | None = None` to root `Settings` in `src/booking_agent/settings.py`

## 2. MetaClient

- [ ] 2.1 Create `src/booking_agent/integrations/meta/client.py` with `MetaClient` dataclass wrapping `httpx.AsyncClient`
- [ ] 2.2 Implement `send_text(platform, recipient_id, text, token)` — Messenger/Instagram: `POST /me/messages` with `Authorization: Bearer` header; WhatsApp: `POST /{phone_number_id}/messages` with `messaging_product: "whatsapp"` top-level field and `Authorization: Bearer` header
- [ ] 2.3 Implement `send_typing_on(platform, recipient_id, token)` — Messenger/Instagram only: sender action `typing_on`
- [ ] 2.4 Implement `mark_seen(platform, recipient_id, token)` — Messenger/Instagram only: sender action `mark_seen`
- [ ] 2.5 Implement `download_media(url, token)` — GET with Authorization header, return bytes
- [ ] 2.6 Implement `get_whatsapp_media_url(media_id, token)` — resolve WhatsApp media_id to download URL
- [ ] 2.7 Implement `send_whatsapp_template(phone_number_id, to, template_name, language_code, components, token)` — WhatsApp template message API with `messaging_product: "whatsapp"`, `type: "template"`, and structured `components: [{type: "body", parameters: [{type: "text", text: "value"}]}]`
- [ ] 2.8 All methods raise `MetaClientError(RuntimeError)` on non-2xx, never propagate `httpx` exceptions

## 3. Payload Parser

- [ ] 3.1 Create `src/booking_agent/integrations/meta/_parser.py` with `MetaEvent` dataclass
- [ ] 3.2 Implement `parse_webhook_event(body: dict) -> list[MetaEvent]` — detect platform from payload structure
- [ ] 3.3 Handle text messages across all three platforms
- [ ] 3.4 Extract `contacts[0].profile.name` as `sender_name` from WhatsApp payloads (fallback to `sender_id` if absent)
- [ ] 3.5 Handle image attachments (extract media URL for Messenger/Instagram, media_id for WhatsApp)
- [ ] 3.5 Handle audio/voice note attachments
- [ ] 3.6 Handle video and unsupported attachment types (set message_type, no media_url)

## 4. Media Transcription

- [ ] 4.1 Add `_transcribe_audio(audio_bytes: bytes) -> str` helper — POST to Azure OpenAI Whisper endpoint, return transcript
- [ ] 4.2 Add `_describe_image(image_bytes: bytes) -> str` helper — POST to Azure OpenAI GPT-4o vision, return description
- [ ] 4.3 Integrate transcription into webhook flow: audio → `[Voice note]: <transcript>`, image → `[Image]: <description>`, video → `[Customer sent a video attachment]`

## 5. Webhook Router

- [ ] 5.1 Create `src/booking_agent/integrations/meta/webhook.py` with `create_meta_router() -> APIRouter`
- [ ] 5.2 Implement `GET /webhook/meta` — verify `hub.mode == "subscribe"` and `hub.verify_token` matches, return `hub.challenge` as plain text 200
- [ ] 5.3 Implement `POST /webhook/meta` — verify `X-Hub-Signature-256` HMAC-SHA256 signature
- [ ] 5.4 Parse events, look up access token from settings by page_id/phone_number_id
- [ ] 5.5 Send `mark_seen` + `typing_on` immediately on event receipt
- [ ] 5.6 Transcribe media if applicable (text, image, audio)
- [ ] 5.7 `CustomerService.get_or_create(name=sender_name or sender_id, email=None, phone=sender_id if WhatsApp else None)` — use `contacts[0].profile.name` for WhatsApp, sender_id for Messenger/Instagram
- [ ] 5.8 `ChatService.get_or_create_conversation(customer_id, platform, platform_conversation_id=sender_id)`
- [ ] 5.9 Handle conversation status routing: PENDING_HUMAN/HUMAN_ACTIVE → store message + reply holding text; RESOLVED → re-open as ACTIVE; ACTIVE → run agent
- [ ] 5.10 Run agent with existing pipeline (same deps construction as `/chat/message`)
- [ ] 5.11 Handle escalation (ESCALATE_TO_HUMAN) — same flow as web chat
- [ ] 5.12 Send reply via `MetaClient.send_text()`
- [ ] 5.13 Return HTTP 200 immediately (process in background if needed)

## 6. App Integration

- [ ] 6.1 Modify `src/booking_agent/api/app.py` — conditionally mount webhook router when `settings.meta` is not None
- [ ] 6.2 In lifespan: create `MetaClient` instance and store on `app.state.meta_client`
- [ ] 6.3 Move `httpx` from `[dependency-groups] dev` to `[project] dependencies` in `pyproject.toml`
- [ ] 6.4 Add `apscheduler>=3.10` to `[project] dependencies` in `pyproject.toml`
- [ ] 6.5 Run `uv sync` to update lockfile

## 7. Staff Reply Bridge

- [ ] 7.1 Modify `src/booking_agent/api/routes/chat.py` `staff_message()` — after persisting message and WebSocket push, check `conversation.platform != Platform.WEB`
- [ ] 7.2 If non-WEB: look up token from `settings.meta`, call `MetaClient.send_text()` fire-and-forget
- [ ] 7.3 Log failures, don't block the response

## 8. Template Message Triggers

- [ ] 8.1 Add `_send_booking_confirmation_template(appointment, customer)` helper in `integrations/meta/`
- [ ] 8.2 Add `_send_booking_cancellation_template(appointment, customer)` helper
- [ ] 8.3 Add `_send_appointment_updated_template(appointment, customer, old_start_time, old_end_time)` helper — sends WhatsApp template or Messenger/Instagram text based on customer's conversation platform
- [ ] 8.4 Add `_send_re_engagement_template(customer)` helper
- [ ] 8.5 Modify `AppointmentService.create()` — fire-and-forget confirmation template after successful create
- [ ] 8.6 Modify `AppointmentService.cancel()` — fire-and-forget cancellation template after successful cancel
- [ ] 8.7 Modify `resolve_conversation()` route — fire-and-forget re-engagement template after resolve

## 9. Appointment Reminder Scheduler

- [ ] 9.1 Create `src/booking_agent/integrations/meta/scheduler.py` with APScheduler job
- [ ] 9.2 Job queries appointments where `status == confirmed AND reminder_sent == False AND start_time IN [now + reminder_hours, now + reminder_hours + 15min]`
- [ ] 9.3 For each appointment: look up customer phone, send WhatsApp reminder template, set `reminder_sent = True`
- [ ] 9.4 Start scheduler in `lifespan()` when `settings.meta` is configured, shut down on exit

## 10. Database Migration

- [ ] 10.1 Create Alembic migration: add `reminder_sent` boolean column (NOT NULL, server_default=False) to `appointments` table
- [ ] 10.2 Add `reminder_sent: Mapped[bool]` to `Appointment` ORM model
- [ ] 10.3 Add `reminder_sent: bool = False` to `Appointment` domain model
- [ ] 10.4 Run `uv run alembic upgrade head` and verify migration applies cleanly

## 11. Verification

- [ ] 11.1 Verify `GET /webhook/meta` returns challenge when verify_token matches, 403 when it doesn't
- [ ] 11.2 Verify `POST /webhook/meta` rejects requests with invalid HMAC signature (403)
- [ ] 11.3 Verify incoming Messenger text message creates customer, creates conversation, runs agent, sends reply
- [ ] 11.4 Verify incoming Instagram text message routes correctly (platform=instagram)
- [ ] 11.5 Verify incoming WhatsApp text message routes correctly (platform=whatsapp)
- [ ] 11.6 Verify image attachment is transcribed via vision and injected as `[Image]: <description>`
- [ ] 11.7 Verify audio attachment is transcribed via Whisper and injected as `[Voice note]: <transcript>`
- [ ] 11.8 Verify RESOLVED conversation is re-opened when customer sends new message
- [ ] 11.9 Verify PENDING_HUMAN/HUMAN_ACTIVE conversations store message without running agent
- [ ] 11.10 Verify staff reply is sent back to Meta thread when platform is not WEB
- [ ] 11.11 Verify booking confirmation template is sent after appointment creation
- [ ] 11.12 Verify appointment reminder scheduler sends templates for upcoming appointments
- [ ] 11.13 Verify `reminder_sent` is set to True after reminder is sent
- [ ] 11.14 Verify Meta integration is fully disabled when `settings.meta` is None
