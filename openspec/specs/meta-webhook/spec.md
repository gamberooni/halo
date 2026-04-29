## ADDED Requirements

### Requirement: Inbound webhook updates preferred channel on every message
After resolving the customer via `CustomerService.get_or_create()`, the webhook handler SHALL call `CustomerService.set_preferred_channel_if_unset(customer_id, platform)` on every inbound message. This call is made synchronously within the request before the agent pipeline runs. Failures SHALL be logged but SHALL NOT block message processing.

#### Scenario: First WhatsApp message sets preferred channel
- **WHEN** a new WhatsApp message arrives for a customer with `preferred_channel=None`
- **THEN** `set_preferred_channel_if_unset` is called and `preferred_channel` is set to `WHATSAPP`

#### Scenario: Manual override not overwritten by inbound message
- **WHEN** a Messenger message arrives for a customer with `preferred_channel=WHATSAPP` and `preferred_channel_manual=True`
- **THEN** `preferred_channel` remains `WHATSAPP`
