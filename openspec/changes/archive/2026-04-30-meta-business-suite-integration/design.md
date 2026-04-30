## Context

The booking agent has a mature chat pipeline: WebSocket and REST endpoints receive customer messages, route them through a pydantic-ai agent with 14 booking tools, handle escalation to human staff, and stream replies back. The `Platform` enum already includes `WHATSAPP` and `INSTAGRAM` values, and `Conversation.platform_conversation_id` is designed to store external thread IDs. However, no external platform actually feeds messages into this pipeline — only the web frontend does.

Meta's three messaging platforms (Messenger, Instagram, WhatsApp) all use the same webhook + Graph API pattern. A single webhook endpoint can handle all three by detecting the platform from the payload structure. Outbound messages go through the Graph API with platform-specific URL paths but the same HTTP client.

## Goals / Non-Goals

**Goals:**

- Receive customer messages from Messenger, Instagram, and WhatsApp via a single webhook endpoint
- Route all three platforms through the existing chat pipeline (agent runs, escalation works, staff takeover works)
- Send agent and staff replies back to the correct Meta thread
- Handle images and voice notes via AI transcription (Azure OpenAI vision + Whisper)
- Send read receipts and typing indicators on Messenger/Instagram
- Send WhatsApp template messages for booking confirmations, cancellations, reminders, and re-engagement
- Schedule appointment reminders via a background job
- Track which appointments have had reminders sent to avoid duplicates

**Non-Goals:**

- Proactive messaging outside of templates (requires 24-hour window)
- Button/quick-reply/interactive message handling (future enhancement)
- Media sending (agent only sends text replies)
- Multi-tenancy (multiple businesses per deployment)
- Media transcription for video (too expensive, placeholder only)
- Managing webhook subscriptions or template approvals programmatically (done in Meta Portal)

## Decisions

### 1. Single webhook endpoint for all three platforms

**Choice**: One `POST /webhook/meta` endpoint receives all events. The parser (`_parser.py`) detects the platform from the payload structure: WhatsApp events have `entry[].changes[].field == "messages"`, Messenger/Instagram events use `entry[].messaging[]` with the page ID distinguishing them.

**Rationale**: Meta's app dashboard lets you register one callback URL shared across Messenger, Instagram, and WhatsApp products. This avoids running three separate endpoints and simplifies signature verification (one `APP_SECRET`).

**Alternatives considered**:
- Three separate endpoints (`/webhook/messenger`, `/webhook/instagram`, `/webhook/whatsapp`) — Meta doesn't require this; adds unnecessary routing complexity
- Separate apps per platform — defeats the purpose of unified management

### 2. MetaClient as a stateless dataclass with httpx.AsyncClient

**Choice**: `MetaClient` is a `@dataclass` that wraps a shared `httpx.AsyncClient`. Methods take `access_token` as a parameter rather than storing it, because different pages/phone numbers have different tokens.

```python
@dataclass
class MetaClient:
    _client: httpx.AsyncClient
    graph_api_version: str

    async def send_text(self, platform: Platform, recipient_id: str, text: str, token: str) -> None: ...
    async def send_typing_on(self, platform: Platform, recipient_id: str, token: str) -> None: ...
    async def mark_seen(self, platform: Platform, recipient_id: str, token: str) -> None: ...
    async def download_media(self, url: str, token: str | None = None) -> bytes: ...
    async def send_whatsapp_template(self, phone_number_id: str, to: str, template_name: str, language_code: str, components: list[dict], token: str) -> None: ...
```

**Rationale**: The client is created once in the app lifespan and stored on `app.state.meta_client`. Methods are stateless — token is passed per-call because the same client handles multiple pages/numbers.

**Auth pattern**: All outbound Graph API calls use `Authorization: Bearer {token}` as an HTTP header (not a query parameter). This is consistent across Messenger, Instagram, and WhatsApp Cloud API.

**WhatsApp payload format**: Every WhatsApp outbound message payload MUST include `"messaging_product": "whatsapp"` as a top-level field. Text messages use `{"messaging_product": "whatsapp", "to": "...", "type": "text", "text": {"body": "..."}}`. Missing this field results in an API error.

**WhatsApp template components structure**: Template messages use a structured `components` array:
```python
{
    "messaging_product": "whatsapp",
    "to": "+60123456789",
    "type": "template",
    "template": {
        "name": "booking_confirmation",
        "language": {"code": "en_US"},
        "components": [
            {
                "type": "body",
                "parameters": [
                    {"type": "text", "text": "Jane Doe"},
                    {"type": "text", "text": "Haircut"},
                    {"type": "text", "text": "May 15, 2026 at 2:00 PM"},
                    {"type": "text", "text": "Sarah"},
                ]
            }
        ]
    }
}
```
Parameters are positional (matching `{{1}}`, `{{2}}`, etc. in the template body) and each must have `{"type": "text", "text": "value"}` format.

### 3. Payload parser returns a list of MetaEvent objects

**Choice**: A single webhook POST can contain multiple events (e.g., two messages in one batch). The parser returns `list[MetaEvent]` where each event is a dataclass with `platform`, `sender_id`, `page_id`, `message_type`, `text`, `media_url`, `media_id`, `sender_name`, and `raw` fields.

**Rationale**: Meta batches events. Processing them individually avoids mixing state. The `page_id` field is used to look up the correct access token from settings.

**WhatsApp contact name extraction**: WhatsApp webhook payloads include a `contacts` array at `entry[0].changes[0].value.contacts[0]` with `profile.name` containing the customer's display name. This is used as the customer's initial name (instead of just the phone number). The sender_id is the phone number in WhatsApp.

### 4. Media transcription via Azure OpenAI

**Choice**: Reuse the existing `settings.azure_openai` configuration for both vision and audio transcription.

- **Audio**: Download raw bytes from Meta CDN → POST to Azure OpenAI Whisper endpoint (`/audio/transcriptions`) → transcript string
- **Image**: Download bytes → base64 encode → POST to Azure OpenAI chat completions with `gpt-4o` model and image URL in the user message → description string
- **Video**: Placeholder only (`[Customer sent a video attachment]`)

**Rationale**: No new credentials or services. Azure OpenAI already supports both Whisper and GPT-4o vision. The transcription happens synchronously before the agent runs (the agent needs the text input).

**Alternatives considered**:
- Download media lazily and pass URLs to the agent — agent tools don't support multimodal input; transcription must happen before the agent
- Use a separate Speech-to-Text service — adds a new dependency and credential for no benefit

### 5. Customer identity: use contact name when available, sender_id as fallback

**Choice**: When a new Meta customer is encountered, `CustomerService.get_or_create(name=sender_name or sender_id, email=None)` is called. For WhatsApp, the `contacts[0].profile.name` from the webhook payload provides the customer's display name. For Messenger/Instagram, the sender's name is not directly in the webhook payload (only the PSID/IGSID) — the sender_id is used as the name. Email is left `None` in all cases.

**Rationale**: WhatsApp provides the customer's name for free via the `contacts` field. Using it improves the staff experience (seeing "Jane Doe" instead of "+60123456789"). Messenger/Instagram would require a separate Graph API call to resolve the PSID to a name, which adds latency — using sender_id as the name is acceptable for now (staff can update it later).

### 6. Conversation re-opening on RESOLVED status

**Choice**: When a message arrives for a `RESOLVED` conversation, the webhook handler re-opens it by setting status to `ACTIVE` before processing the message through the agent.

**Rationale**: Customers on WhatsApp/Messenger don't see "resolved" status — they just send another message. Re-opening avoids rejecting legitimate follow-up messages. The web chat explicitly closes with a message, but Meta customers have no such boundary.

### 7. Staff reply bridge: post-send hook in staff_message route

**Choice**: After the existing `POST /chat/staff-message` route persists the message and pushes to WebSocket, check `conversation.platform != Platform.WEB`. If non-WEB, call `MetaClient.send_text()` to push the staff reply to the Meta thread.

**Rationale**: Minimal change to the existing flow. The bridge is a fire-and-forget call — failures are logged but don't affect the response. Staff don't need to know which platform the customer is on.

### 8. Template message triggers: fire-and-forget in service layer

**Choice**: After successful `AppointmentService.create()`, fire `asyncio.create_task(send_booking_confirmation(appointment, customer, ...))`. Same pattern for `cancel()` (cancellation template) and chat resolution (re-engagement template). Each trigger checks that `settings.meta` is configured and the customer has a phone number.

**Rationale**: Template failures must never block the booking operation. `asyncio.create_task()` is lightweight and runs in the same event loop. If it fails, the booking still succeeds — staff can manually notify the customer.

**Alternatives considered**:
- Event-driven (signal/slot pattern) — over-engineered for 3 triggers
- Background task queue (Celery/RQ) — infrastructure overhead for fire-and-forget calls

### 9. APScheduler for appointment reminders

**Choice**: Use `apscheduler.AsyncIOScheduler` with a single job running every 15 minutes. The job queries appointments in the reminder window `[now + reminder_hours, now + reminder_hours + 15min]` that are confirmed and not yet reminded (`reminder_sent = False`). For each, send the WhatsApp template and set `reminder_sent = True`.

**Rationale**: APScheduler runs in-process, requires no external infrastructure (no Redis/Celery), and integrates with the existing asyncio event loop. 15-minute granularity is sufficient for appointment reminders.

**Alternatives considered**:
- Celery beat — requires Redis/RabbitMQ, massive overhead for one periodic job
- cron job calling an API endpoint — requires external scheduling infrastructure
- PostgreSQL `pg_cron` — couples scheduling to the database

### 10. `reminder_sent` column on appointments table

**Choice**: Add `reminder_sent: bool` column (default `False`, NOT NULL) to the `appointments` table via Alembic migration. Set to `True` after successfully sending a reminder. The scheduler queries `WHERE reminder_sent = False AND status = 'confirmed'`.

**Rationale**: Survives server restarts (unlike in-memory set). Simple boolean check. No new table needed.

### 11. Webhook signature verification: HMAC-SHA256

**Choice**: For every `POST /webhook/meta`, read the raw body bytes, compute `HMAC-SHA256(app_secret, raw_body)`, and compare with the `X-Hub-Signature-256` header value. Reject with 403 on mismatch.

**Rationale**: This is Meta's standard verification mechanism. Prevents spoofed webhook calls. The `APP_SECRET` comes from `settings.meta.app_secret`.

### 12. Settings structure: MetaSettings as optional nested section

**Choice**: Add `meta: MetaSettings | None = None` to the root `Settings`. When `None`, the webhook router is not mounted, no outbound calls are attempted, and the scheduler doesn't start. This makes Meta integration fully opt-in.

**Rationale**: Existing deployments without Meta configuration continue to work unchanged. The `| None` default means no env vars need to be set.

### 13. Access token lookup: dict keyed by page_id or phone_number_id

**Choice**: `MetaSettings` contains `page_access_tokens: dict[str, str]` and `phone_number_ids: dict[str, str]`. Keys are page IDs (for Messenger/Instagram) or phone number IDs (for WhatsApp). Values are access tokens. The webhook handler looks up the token using the `page_id` from the parsed event.

**Rationale**: A single app can serve multiple pages or phone numbers. The dict structure allows per-page/number tokens without hardcoding. pydantic-settings with `env_nested_delimiter="__"` maps `BOOKING_AGENT__META__PAGE_ACCESS_TOKENS__12345=EAA...` to `{"12345": "EAA..."}`.

## Risks / Trade-offs

- **[Meta API rate limits]** → WhatsApp has per-phone-number limits (e.g., 1000 conversations per 24h). Messenger/Instagram have per-page limits. Mitigated by the business scale being small; rate limit errors from MetaClient are logged but don't crash the app.
- **[Webhook must return 200 fast]** → Meta retries on non-200 or timeout (20s). The webhook handler fires background tasks for processing and returns 200 immediately. If processing fails, the message is lost. Mitigated by logging all errors.
- **[Template approval delays]** → WhatsApp templates must be approved by Meta before use (minutes to hours). If a template is not yet approved, the send call fails gracefully — logged, not retried.
- **[Audio transcription latency]** → Whisper API call adds 1-3 seconds per voice note. The customer sees typing indicators during this time. Acceptable for the user experience.
- **[Cloudflare/ngrok tunnel instability]** → Local dev tunnels can drop connections. Mitigated by the docs recommending persistent tunnels and the fact that Meta retries failed webhook deliveries up to 3 times.
- **[ reminder_sent column migration]** → Adding a non-nullable boolean with `server_default=False` is safe for existing rows. No data migration needed.

## Open Questions

- Should the re-engagement template be sent only on WhatsApp, or also on Messenger/Instagram? (Current plan: WhatsApp only, since Messenger/Instagram have a 24-hour window for free-form replies and don't require templates for re-engagement within that window.)
- Should we add a "media received" indicator in the web admin chat view? (Currently staff can't see that a customer sent an image — they only see the `[Image]: <description>` text. Future enhancement.)

## Validation Against Meta API Documentation

This design was validated on 2026-04-29 against the following sources:

- **WhatsApp Cloud API webhook payload**: Confirmed via `GiladShekalim/Book_Haircut_at_Edna` (FastAPI + WhatsApp Cloud API) — `entry[0].changes[0].value.messages[0]` structure, `contacts[0].profile.name` for sender name, `message.type` field for message type detection.
- **WhatsApp send message API**: Confirmed via same reference — `POST https://graph.facebook.com/v{version}/{phone_number_id}/messages` with `Authorization: Bearer` header, `"messaging_product": "whatsapp"` required field, text payload `{"messaging_product": "whatsapp", "to": "...", "type": "text", "text": {"body": "..."}}`.
- **WhatsApp template components structure**: Confirmed via `gokapso/whatsapp-cloud-inbox` (637 stars) — templates use `components: [{type: "body", parameters: [{type: "text", text: "..."}]}]` with positional parameters matching `{{1}}`, `{{2}}` etc.
- **Graph API version**: v18.0–v24.0 seen in reference implementations. v21.0 is valid and configurable via settings.
- **Messenger webhook verification**: Confirmed via `jeremialcala/wh-python-fastapi-messenger` — GET endpoint checks `hub.mode == "subscribe"` and `hub.verify_token` matches, returns `hub.challenge`.
- **Signature verification**: `X-Hub-Signature-256` with HMAC-SHA256 using `app_secret` — standard Meta pattern confirmed across all references.

### Corrections made during validation

1. Added `"messaging_product": "whatsapp"` as required top-level field for all WhatsApp outbound payloads (was missing)
2. Changed auth pattern to `Authorization: Bearer` header consistently (was inconsistent — "query parameter" mentioned for Messenger)
3. Specified exact WhatsApp template `components` structure with positional `{type: "text", text: "value"}` parameters (was vague `list[dict]`)
4. Added `contacts[0].profile.name` extraction for WhatsApp customer name (was using phone number as name)
5. Added `sender_name` field to `MetaEvent` dataclass (was missing)
