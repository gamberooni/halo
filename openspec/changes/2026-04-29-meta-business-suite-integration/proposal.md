## Why

The booking agent currently only reaches customers through the web chat interface. Most appointment-based businesses communicate with their customers via Meta platforms — Facebook Messenger, Instagram DMs, and WhatsApp. Without these channels, the agent is limited to customers who visit the business's website. Integrating Meta Business Suite unlocks three high-traffic messaging channels through a single webhook, letting customers book, check availability, and get reminders on the platform they already use.

## What Changes

- Add a `MetaClient` async HTTP client for outbound Graph API calls (send text, send template, send typing indicators, mark seen, download media)
- Add a webhook parser that normalizes incoming events from Messenger, Instagram, and WhatsApp into a unified `MetaEvent` format
- Add a public `POST /webhook/meta` endpoint that receives Meta events, verifies signatures, transcribes media (images via GPT-4o vision, audio via Whisper), and routes messages through the existing chat pipeline
- Add a public `GET /webhook/meta` endpoint for Meta webhook verification challenge
- Add a `MetaSettings` pydantic-settings section for verify token, app secret, page access tokens, phone number IDs, and template names
- Bridge staff replies back to Meta threads when a staff member sends a message in a non-WEB conversation
- Add WhatsApp template message sending for booking confirmation, cancellation, appointment reminders (scheduled), and re-engagement after session close
- Add an APScheduler background job that sends appointment reminders via WhatsApp template
- Add `reminder_sent` boolean column to the `appointments` table for reminder deduplication
- Move `httpx` from dev dependencies to production dependencies
- Add `apscheduler` as a production dependency

### Media Handling

- **Audio/voice notes**: Download from Meta CDN → Azure OpenAI Whisper → transcript injected as `[Voice note]: <transcript>`
- **Images**: Download from Meta CDN → Azure OpenAI GPT-4o vision → description injected as `[Image]: <description>`
- **Video**: Inject `[Customer sent a video attachment]` placeholder
- **Unsupported**: Inject `[Customer sent an unsupported attachment]` placeholder

### Read Receipts and Typing Indicators

- On receiving a message: immediately send `mark_seen` then `typing_on` sender actions (Messenger/Instagram only; WhatsApp has no equivalent API)
- Before sending the reply: send `typing_on` again to indicate response is coming

### WhatsApp Template Messages

- `booking_confirmation` — sent after successful appointment creation
- `booking_cancellation` — sent after appointment cancellation
- `appointment_updated` — sent after appointment edit (service/time/employee change)
- `appointment_reminder` — sent N hours before appointment (configurable, default 24h) via APScheduler job every 15 minutes
- `re_engagement` — sent after a chat session is resolved

## Capabilities

### New Capabilities

- `meta-webhook`: Public FastAPI router handling Meta webhook verification (GET) and event processing (POST) for Messenger, Instagram, and WhatsApp. Signature verification, payload parsing, media transcription, and message routing through the existing chat pipeline.
- `meta-client`: Async HTTP client (`httpx`) for outbound Meta Graph API calls. Handles text messages, WhatsApp templates, typing indicators, read receipts, and media downloads. One client shared across the application.
- `meta-scheduler`: APScheduler background job that runs every 15 minutes to send WhatsApp appointment reminders. Tracks sent reminders via `reminder_sent` column on appointments.

### Modified Capabilities

- `http-api`: Add `GET /webhook/meta` and `POST /webhook/meta` as public (unauthenticated) endpoints. Conditionally mount the webhook router when `settings.meta` is configured.
- `chat-messaging`: Staff messages sent via `POST /chat/staff-message` are bridged to Meta threads when the conversation platform is not `WEB`.
- `data-persistence`: Add `reminder_sent` boolean column (default `false`) to the `appointments` table via Alembic migration.

## Impact

- **New package**: `src/booking_agent/integrations/__init__.py`, `src/booking_agent/integrations/meta/__init__.py`
- **New files**: `integrations/meta/settings.py`, `integrations/meta/client.py`, `integrations/meta/_parser.py`, `integrations/meta/webhook.py`, `integrations/meta/scheduler.py`
- **Modified**: `src/booking_agent/settings.py` — add `meta: MetaSettings | None = None`
- **Modified**: `src/booking_agent/api/app.py` — conditionally mount webhook router, start scheduler in lifespan
- **Modified**: `src/booking_agent/api/routes/chat.py` — staff reply bridge to Meta
- **Modified**: `src/booking_agent/domain/appointments/service.py` — fire-and-forget template messages on create/cancel
- **Modified**: `src/booking_agent/api/routes/appointments.py` — fire-and-forget notification on update
- **Modified**: `src/booking_agent/domain/chat/service.py` — fire-and-forget re-engagement template on resolve
- **Modified**: `pyproject.toml` — move `httpx` to prod deps, add `apscheduler`
- **Database**: Alembic migration for `reminder_sent` column on `appointments`
- **Docs**: `docs/meta-business-suite-integration.md`, `docs/local-dev-tunnels.md` (already written)
