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
