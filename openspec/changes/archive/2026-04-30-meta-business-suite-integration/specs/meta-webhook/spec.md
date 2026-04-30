## ADDED Requirements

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

---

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
