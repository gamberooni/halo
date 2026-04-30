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
