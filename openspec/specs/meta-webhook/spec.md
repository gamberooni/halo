## ADDED Requirements

### Requirement: Inbound webhook updates preferred channel on every message
After resolving the customer via `CustomerService.get_or_create()`, the webhook handler SHALL call `CustomerService.set_preferred_channel_if_unset(customer_id, platform)` on every inbound message. This call is made synchronously within the request before the agent pipeline runs. Failures SHALL be logged but SHALL NOT block message processing.

#### Scenario: First WhatsApp message sets preferred channel
- **WHEN** a new WhatsApp message arrives for a customer with `preferred_channel=None`
- **THEN** `set_preferred_channel_if_unset` is called and `preferred_channel` is set to `WHATSAPP`

#### Scenario: Manual override not overwritten by inbound message
- **WHEN** a Messenger message arrives for a customer with `preferred_channel=WHATSAPP` and `preferred_channel_manual=True`
- **THEN** `preferred_channel` remains `WHATSAPP`

### Requirement: Meta webhook agent invocation applies input guardrail and output scrubber
When the Meta webhook handler invokes the booking agent, it SHALL:
1. Run `check_input(message_text, settings.guardrails)` before calling `agent.run()`. If `GuardResult.blocked` is `True`, the handler SHALL use `REDIRECT_MESSAGE` as the reply text without invoking the agent.
2. After the agent produces a reply, apply `scrub_output(reply_text, settings.guardrails)` before persisting the message and sending it back via the Meta platform API.

These hooks SHALL be applied on all inbound platform message types (text, audio-transcribed, image-described).

#### Scenario: Injection-pattern message via WhatsApp receives redirect without agent call
- **WHEN** an inbound WhatsApp message matches a prompt-injection pattern
- **THEN** the `REDIRECT_MESSAGE` is sent back to the customer via the Meta platform API and the agent is NOT invoked

#### Scenario: PII in agent reply is scrubbed before sending to Meta platform
- **WHEN** the agent's reply to a WhatsApp message contains an email or phone number
- **THEN** the message sent to the Meta platform API and stored in the DB both contain `[REDACTED]` in place of the PII

---

## ADDED Requirements

### Requirement: MetaClient exposes a blast send helper for all message types
The system SHALL add a `send_blast_message(platform, recipient_id, message_type, message_body, template_name, template_variables, media_url, media_id, buttons, cards, token, phone_number_id)` method to `MetaClient`. The method SHALL dispatch to the correct underlying send method based on `message_type`:

| `message_type` | Delegates to |
|---|---|
| `text` | `send_text()` |
| `template` | `send_whatsapp_template()` |
| `image` | `send_image()` |
| `video` | `send_video()` |
| `document` | `send_document()` |
| `template_media` | `send_template_media()` |
| `interactive` | `send_interactive()` |
| `carousel` | `send_carousel()` |

The method SHALL return the `message_id` string from the Meta API response (for storage in `BlastRecipient.meta_message_id`). It SHALL raise `MetaClientError` on any non-2xx response. It SHALL NOT catch or suppress errors.

#### Scenario: Blast text message delegates to send_text
- **WHEN** `send_blast_message(platform=MESSENGER, message_type="text", message_body="Hi!", ...)` is called
- **THEN** `send_text(platform=MESSENGER, ...)` is called internally and the response `message_id` is returned

#### Scenario: Blast template message delegates to send_whatsapp_template
- **WHEN** `send_blast_message(platform=WHATSAPP, message_type="template", template_name="promo", template_variables=["Jane"], ...)` is called
- **THEN** `send_whatsapp_template(...)` is called with the correct components structure

#### Scenario: Blast image message delegates to send_image
- **WHEN** `send_blast_message(platform=INSTAGRAM, message_type="image", media_url="https://...", ...)` is called
- **THEN** `send_image(platform=INSTAGRAM, media_url="https://...", ...)` is called internally

#### Scenario: send_blast_message returns meta_message_id
- **WHEN** any `send_blast_message()` call succeeds
- **THEN** the `message_id` field from the Meta API JSON response is returned as a string

### Requirement: MetaClient exposes rich media send methods
The system SHALL add the following methods to `MetaClient`:

- `send_image(platform, recipient_id, media_url_or_id, caption, token, phone_number_id)` — sends an image attachment; WhatsApp accepts `media_id` or `link`; Messenger/Instagram use `attachment` type `image` with `payload.url`
- `send_video(platform, recipient_id, media_url_or_id, caption, token, phone_number_id)` — same pattern as `send_image` for video
- `send_document(platform, recipient_id, media_url_or_id, filename, token, phone_number_id)` — file attachment; WhatsApp `document` type; Messenger/Instagram `file` type
- `send_interactive(platform, recipient_id, body_text, buttons, token, phone_number_id)` — WhatsApp: `interactive` message with `type: button` (up to 3 quick-reply buttons) or `type: cta_url` (1 CTA button); Messenger/Instagram: `quick_replies` or `buttons` template
- `send_carousel(platform, recipient_id, cards, token)` — Messenger/Instagram `generic` template with multiple elements; SHALL raise `MetaClientError("Carousel not supported on WhatsApp")` if `platform=WHATSAPP`
- `send_template_media(phone_number_id, to, template_name, language_code, media_id, body_variables, token)` — WhatsApp template with a `header` component of `type: image` using the given `media_id`
- `upload_media(platform, file_bytes, content_type, token, phone_number_id)` — calls Meta media upload endpoint; returns `media_id` string

All new methods SHALL raise `MetaClientError` on non-2xx. All new methods SHALL NOT catch `httpx` exceptions directly — let them propagate as `MetaClientError` after wrapping.

#### Scenario: send_carousel raises for WhatsApp
- **WHEN** `send_carousel(platform=WHATSAPP, ...)` is called
- **THEN** `MetaClientError("Carousel not supported on WhatsApp")` is raised before any HTTP call

#### Scenario: upload_media returns media_id
- **WHEN** `upload_media(platform=WHATSAPP, file_bytes=b"...", content_type="image/jpeg", ...)` is called
- **THEN** the Meta media upload API is called and the returned `id` field is returned as a string

### Requirement: Webhook handler detects opt-out and re-subscribe keywords
The system SHALL check inbound message text for opt-out and re-subscribe keywords immediately after the message is persisted.

Opt-out keywords (case-insensitive, stripped): "STOP", "Unsubscribe", "Berhenti", "Opt out"
Re-subscribe keywords (case-insensitive, stripped): "START", "Subscribe", "Langgan"

On opt-out keyword detection:
1. Call `OptOutDAO.create(customer_id, platform)` — idempotent (no error if already opted out)
2. Send a confirmation reply via `MetaClient`: "You have been unsubscribed from broadcast messages on this channel. Reply START to re-subscribe."
3. Do NOT further process the message through the agent pipeline

On re-subscribe keyword detection:
1. Call `OptOutDAO.delete(customer_id, platform)` — no error if not opted out
2. Send a confirmation reply: "You are now re-subscribed to broadcast messages on this channel."
3. Do NOT further process through the agent pipeline

#### Scenario: STOP triggers opt-out
- **WHEN** an inbound WhatsApp message contains the text "STOP"
- **THEN** an opt-out record is created for the sender's customer_id and WHATSAPP platform, and a confirmation reply is sent

#### Scenario: Opt-out is case-insensitive
- **WHEN** an inbound message contains "stop" or "Stop" or "STOP"
- **THEN** opt-out is triggered

#### Scenario: START clears opt-out
- **WHEN** an inbound WhatsApp message contains the text "START" and the customer has an existing opt-out
- **THEN** the opt-out record is deleted and a re-subscribe confirmation reply is sent

#### Scenario: Non-keyword message is unaffected
- **WHEN** an inbound message does not match any keyword
- **THEN** opt-out logic is skipped and the message is processed normally through the agent pipeline

### Requirement: Webhook handler processes delivery and read receipt status events
The system SHALL handle `messages[].statuses[]` events in the Meta webhook payload. For each status event with `status: delivered` or `status: read`:

1. Extract `id` (the `message_id`), `status`, and `timestamp`
2. Call `BlastRecipientDAO.get_by_meta_message_id(message_id)`
3. If a matching `BlastRecipient` is found: call `update_delivery(delivery_status, delivered_at or read_at)`. For `read`, also set `delivered_at` if not already set (read implies delivered).
4. If no matching `BlastRecipient` is found: log at DEBUG level and take no further action

Status events with other values (e.g. `sent`, `failed`) SHALL be logged at DEBUG level and ignored for blast analytics purposes.

#### Scenario: Delivered status updates blast recipient
- **WHEN** a webhook event arrives with `status: delivered` and `message_id="wamid.abc"`
- **AND** a `BlastRecipient` with `meta_message_id="wamid.abc"` exists
- **THEN** `BlastRecipient.delivery_status` is set to `delivered` and `delivered_at` is set from the event timestamp

#### Scenario: Read status updates blast recipient and implies delivered
- **WHEN** a webhook event arrives with `status: read` and `message_id="wamid.abc"`
- **AND** the matching `BlastRecipient` has `delivered_at=None`
- **THEN** `BlastRecipient.delivery_status` is set to `read`, `read_at` is set, and `delivered_at` is also set from the same timestamp

#### Scenario: Unknown message_id is ignored
- **WHEN** a webhook `status: delivered` event arrives with a `message_id` not in `blast_recipients`
- **THEN** the event is logged at DEBUG level and no database writes occur

---

### Requirement: Meta integration is configurable via optional settings section
The system SHALL support an optional `meta` section in `Settings` with type `MetaSettings | None = None`. When `None`, all Meta-related features (webhook, client, scheduler) SHALL be completely disabled. `MetaSettings` SHALL contain: `verify_token: str`, `app_secret: str`, `page_access_tokens: dict[str, str]`, `phone_number_ids: dict[str, str]`, `graph_api_version: str = "v21.0"`, template name fields (`template_booking_confirmation`, `template_booking_cancellation`, `template_appointment_updated`, `template_appointment_reminder`, `template_re_engagement`), `template_language_code: str = "en_US"`, and `reminder_hours_before: int = 24`.

#### Scenario: Meta disabled when settings absent
- **WHEN** `BOOKING_AGENT__META__*` environment variables are not set
- **THEN** `settings.meta` is `None`, no webhook router is mounted, no outbound Meta calls are attempted, no scheduler runs

#### Scenario: Meta enabled when settings present
- **WHEN** `BOOKING_AGENT__META__VERIFY_TOKEN` and `BOOKING_AGENT__META__APP_SECRET` are set
- **THEN** `settings.meta` is a `MetaSettings` instance and the webhook router is mounted at `/webhook/meta`

### Requirement: MetaClient provides outbound Graph API communication
The system SHALL provide a `MetaClient` class wrapping an `httpx.AsyncClient` with methods: `send_text`, `send_typing_on`, `mark_seen`, `download_media`, `get_whatsapp_media_url`, and `send_whatsapp_template`. All methods SHALL accept `token: str` as a parameter (not stored on the client). All methods SHALL raise `MetaClientError(RuntimeError)` on non-2xx responses — `httpx` exceptions SHALL never propagate to callers.

#### Scenario: Send text message via Messenger
- **WHEN** `send_text(platform=MESSENGER, recipient_id="123", text="Hello", token="EAA...")` is called
- **THEN** an HTTP POST is made to `https://graph.facebook.com/v21.0/me/messages` with `{recipient: {id: "123"}, message: {text: "Hello"}}` and the `Authorization: Bearer EAA...` header

#### Scenario: Send text message via WhatsApp
- **WHEN** `send_text(platform=WHATSAPP, recipient_id="+60123456789", text="Hello", token="EAA...", phone_number_id="999")` is called
- **THEN** an HTTP POST is made to `https://graph.facebook.com/v21.0/999/messages` with `{messaging_product: "whatsapp", to: "+60123456789", type: "text", text: {body: "Hello"}}` and the `Authorization: Bearer EAA...` header

#### Scenario: Send WhatsApp template message
- **WHEN** `send_whatsapp_template(phone_number_id="999", to="+60123456789", template_name="booking_confirmation", language_code="en_US", components=[...], token="EAA...")` is called
- **THEN** an HTTP POST is made to `https://graph.facebook.com/v21.0/999/messages` with the WhatsApp template message payload

#### Scenario: Typing indicator on Messenger
- **WHEN** `send_typing_on(platform=MESSENGER, recipient_id="123", token="EAA...")` is called
- **THEN** a sender action `typing_on` is sent to the recipient

#### Scenario: Typing indicator on WhatsApp is no-op
- **WHEN** `send_typing_on(platform=WHATSAPP, ...)` is called
- **THEN** no HTTP request is made (WhatsApp has no typing indicator API)

### Requirement: Webhook payload parser normalizes Meta events
The system SHALL provide a `parse_webhook_event(body: dict) -> list[MetaEvent]` function that detects the platform from payload structure and extracts sender ID, message type, text content, and media references. WhatsApp events are detected by `entry[].changes[].field == "messages"`. Messenger/Instagram events use `entry[].messaging[]`.

#### Scenario: Parse WhatsApp text message
- **WHEN** a WhatsApp webhook payload with `entry[0].changes[0].value.messages[0].text.body` is received
- **THEN** a `MetaEvent` with `platform=WHATSAPP`, `message_type="text"`, and `text` populated is returned

#### Scenario: Parse Messenger image attachment
- **WHEN** a Messenger webhook payload with `entry[0].messaging[0].message.attachments[0].type == "image"` is received
- **THEN** a `MetaEvent` with `platform=MESSENGER`, `message_type="image"`, and `media_url` populated is returned

#### Scenario: Multiple events in one payload
- **WHEN** a webhook payload contains two entries
- **THEN** two `MetaEvent` objects are returned

### Requirement: Public webhook endpoint handles Meta verification
The system SHALL expose `GET /webhook/meta` (no authentication required) that responds to Meta's webhook verification challenge. When `hub.mode == "subscribe"` and `hub.verify_token` matches `settings.meta.verify_token`, the endpoint SHALL return `hub.challenge` as plain text with HTTP 200. Otherwise it SHALL return HTTP 403.

#### Scenario: Valid verification request
- **WHEN** `GET /webhook/meta?hub.mode=subscribe&hub.verify_token=my-secret&hub.challenge=challenge-token`
- **AND** `settings.meta.verify_token == "my-secret"`
- **THEN** the response is HTTP 200 with body `challenge-token`

#### Scenario: Invalid verify token
- **WHEN** `GET /webhook/meta?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=xxx`
- **THEN** the response is HTTP 403

### Requirement: Public webhook endpoint receives and processes Meta events
The system SHALL expose `POST /webhook/meta` (no authentication required) that verifies the `X-Hub-Signature-256` header using HMAC-SHA256 with `settings.meta.app_secret`, parses incoming events, and routes them through the chat pipeline. The endpoint SHALL return HTTP 200 immediately regardless of processing outcome (Meta retries on non-200).

#### Scenario: Valid Messenger text message
- **WHEN** a POST with valid signature containing a Messenger text message is received
- **THEN** a customer is created (if new), a conversation is created/retrieved, the message is processed through the agent, and the reply is sent back via `MetaClient.send_text()`

#### Scenario: Invalid signature rejected
- **WHEN** a POST with an invalid `X-Hub-Signature-256` header is received
- **THEN** the response is HTTP 403 and no processing occurs

#### Scenario: Message for resolved conversation re-opens it
- **WHEN** an incoming message arrives for a conversation with status `RESOLVED`
- **THEN** the conversation status is updated to `ACTIVE` and the message is processed through the agent

#### Scenario: Message for human-active conversation stored without agent
- **WHEN** an incoming message arrives for a conversation with status `PENDING_HUMAN` or `HUMAN_ACTIVE`
- **THEN** the message is stored in the conversation history and a holding reply ("Your request is being reviewed") is sent back, but the agent is NOT invoked

### Requirement: Media attachments are transcribed before agent processing
The system SHALL handle image, audio, and video attachments from Meta platforms. Images SHALL be downloaded and described via Azure OpenAI GPT-4o vision. Audio (voice notes) SHALL be downloaded and transcribed via Azure OpenAI Whisper. Video and unsupported types SHALL be replaced with placeholder text. The transcribed text SHALL be injected into the agent input as `[Image]: <description>`, `[Voice note]: <transcript>`, or `[Customer sent a video attachment]`.

#### Scenario: Voice note transcription
- **WHEN** a WhatsApp voice note is received
- **THEN** the audio is downloaded, transcribed via Whisper, and `[Voice note]: <transcript>` is sent to the agent as the message content

#### Scenario: Image description
- **WHEN** a Messenger image is received
- **THEN** the image is downloaded, described via GPT-4o vision, and `[Image]: <description>` is sent to the agent

### Requirement: Read receipts and typing indicators are sent on Messenger and Instagram
On receiving any message from a Messenger or Instagram conversation, the system SHALL immediately send `mark_seen` and `typing_on` sender actions via `MetaClient`. No sender actions are sent for WhatsApp (no API support).

#### Scenario: Typing indicator sent on Messenger message
- **WHEN** a Messenger message is received and processing begins
- **THEN** `mark_seen` and `typing_on` are sent to the sender before the agent is invoked

### Requirement: Staff replies are bridged to Meta threads
When a staff member sends a message via `POST /chat/staff-message` and the conversation platform is not `WEB`, the system SHALL also send the message to the Meta thread via `MetaClient.send_text()`. Failures SHALL be logged but SHALL NOT affect the response or block the staff member.

#### Scenario: Staff reply sent to WhatsApp thread
- **WHEN** a staff member sends a message in a conversation with `platform=WHATSAPP`
- **THEN** the message is persisted, pushed to WebSocket (if connected), AND sent to the WhatsApp thread via MetaClient

#### Scenario: Staff reply not sent for web conversation
- **WHEN** a staff member sends a message in a conversation with `platform=WEB`
- **THEN** the existing behavior applies (persist + WebSocket push only), no MetaClient call is made

### Requirement: WhatsApp template messages are sent on booking events
The system SHALL send WhatsApp template messages (when Meta is configured and the customer has a phone number) for: booking confirmation after `AppointmentService.create()`, booking cancellation after `AppointmentService.cancel()`, appointment update after `PATCH /appointments/{id}`, and re-engagement after chat session resolution. Template sends SHALL be fire-and-forget via `asyncio.create_task()` — failures SHALL NOT block the triggering operation.

#### Scenario: Booking confirmation template sent
- **WHEN** an appointment is successfully created and the customer has a phone number
- **THEN** the `booking_confirmation` WhatsApp template is sent with variables: customer name, service name, date/time, employee name

#### Scenario: Booking update template sent
- **WHEN** an appointment is successfully updated via `PATCH /appointments/{id}` and the customer has a WhatsApp conversation
- **THEN** the `appointment_updated` WhatsApp template is sent with variables: customer name, service name, old date/time, new date/time, employee name

#### Scenario: Booking update notification via Messenger/Instagram
- **WHEN** an appointment is successfully updated and the customer has a Messenger or Instagram conversation
- **THEN** a free-form text message is sent to the customer with the updated appointment details

#### Scenario: Template send failure does not block booking
- **WHEN** the template send call fails (e.g., template not approved)
- **THEN** the appointment is still created/updated successfully, the error is logged

### Requirement: Appointment reminder scheduler sends WhatsApp templates
The system SHALL run a background scheduler (APScheduler) when Meta is configured, executing a job every 15 minutes. The job SHALL query confirmed appointments with `reminder_sent = False` and `start_time` within the reminder window, send the `appointment_reminder` WhatsApp template to each customer, and set `reminder_sent = True`.

#### Scenario: Reminder sent for upcoming appointment
- **WHEN** a confirmed appointment is 24 hours (configurable) in the future and `reminder_sent = False`
- **AND** the scheduler job runs
- **THEN** the reminder template is sent and `reminder_sent` is set to `True`

#### Scenario: Reminder not sent twice
- **WHEN** `reminder_sent = True` for an appointment
- **THEN** the scheduler skips it

## MODIFIED Requirements

### Requirement: Appointments table gains reminder_sent column
The `appointments` table SHALL gain a `reminder_sent` boolean column (NOT NULL, server_default=False). The `Appointment` ORM model and domain model SHALL include this field.

#### Scenario: Existing appointments have reminder_sent = False after migration
- **WHEN** the migration is applied to a DB with existing appointments
- **THEN** all existing rows have `reminder_sent = false`

### Requirement: FastAPI app conditionally mounts Meta webhook router
`create_app()` SHALL include the Meta webhook router when `settings.meta is not None`. The lifespan SHALL create a `MetaClient` instance and store it on `app.state.meta_client`, and start the APScheduler when Meta is configured.

#### Scenario: Meta router mounted when configured
- **WHEN** `settings.meta` is not None
- **THEN** the `/webhook/meta` GET and POST endpoints are available

#### Scenario: Meta router not mounted when not configured
- **WHEN** `settings.meta` is None
- **THEN** requests to `/webhook/meta` fall through to the SPA fallback
