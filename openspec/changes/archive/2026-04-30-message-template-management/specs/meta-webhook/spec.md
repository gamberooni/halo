## ADDED Requirements

### Requirement: Inbound webhook updates preferred channel on every message
After resolving the customer via `CustomerService.get_or_create()`, the webhook handler SHALL call `CustomerService.set_preferred_channel_if_unset(customer_id, platform)` on every inbound message. This call is made synchronously within the request before the agent pipeline runs. Failures SHALL be logged but SHALL NOT block message processing.

#### Scenario: First WhatsApp message sets preferred channel
- **WHEN** a new WhatsApp message arrives for a customer with `preferred_channel=None`
- **THEN** `set_preferred_channel_if_unset` is called and `preferred_channel` is set to `WHATSAPP`

#### Scenario: Manual override not overwritten by inbound message
- **WHEN** a Messenger message arrives for a customer with `preferred_channel=WHATSAPP` and `preferred_channel_manual=True`
- **THEN** `preferred_channel` remains `WHATSAPP`

### Requirement: WhatsApp template dispatch resolves config from DB with settings fallback
When sending any WhatsApp Business template message (confirmation, cancellation, updated, reminder, re-engagement), the dispatch function SHALL query `MetaTemplateConfig` for the corresponding `event_type`. If a row exists, its `template_name` and `language_code` SHALL be used. If no row exists, the function SHALL fall back to the equivalent field in `MetaSettings`. The `session: AsyncSession` required for the DB lookup SHALL be injected into each dispatch function rather than imported from global state.

#### Scenario: DB config used for confirmation template
- **WHEN** `_send_booking_confirmation_template` is called and a `meta_template_configs` row exists for `booking_confirmation`
- **THEN** the WhatsApp API call uses `template_name` and `language_code` from that DB row

#### Scenario: Settings fallback used when no DB config
- **WHEN** no row exists in `meta_template_configs` for `appointment_reminder`
- **THEN** `MetaSettings.template_appointment_reminder` and `MetaSettings.template_language_code` are used in the API call

#### Scenario: Session injection does not block fire-and-forget dispatch
- **WHEN** a booking is confirmed and `_send_booking_confirmation_template` is scheduled as a fire-and-forget task
- **THEN** the task receives a valid `AsyncSession` and completes the DB lookup without error
