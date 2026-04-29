## ADDED Requirements

### Requirement: Customer preferred channel is tracked and auto-detected
The system SHALL add `preferred_channel: Platform | None` and `preferred_channel_manual: bool` fields to the `Customer` domain model. `preferred_channel` defaults to `None`. `preferred_channel_manual` defaults to `False`.

`CustomerService` SHALL expose a method `set_preferred_channel_if_unset(customer_id: str, platform: Platform) -> None` that updates `preferred_channel` to `platform` only when `preferred_channel_manual=False`. If `preferred_channel` is already set to the same value, no update is made (no-op).

`CustomerService.update()` SHALL accept `preferred_channel: Platform | None` and `clear_preferred_channel: bool = False`. When `preferred_channel` is provided, `preferred_channel_manual` is set to `True`. When `clear_preferred_channel=True`, `preferred_channel` is set to `None` and `preferred_channel_manual` is set to `False`.

#### Scenario: Auto-detect sets preferred channel on first inbound message
- **WHEN** a customer has `preferred_channel=None` and `preferred_channel_manual=False`
- **AND** `set_preferred_channel_if_unset(customer_id, Platform.WHATSAPP)` is called
- **THEN** `preferred_channel=WHATSAPP` and `preferred_channel_manual` remains `False`

#### Scenario: Auto-detect does not overwrite manual override
- **WHEN** a customer has `preferred_channel=WHATSAPP` and `preferred_channel_manual=True`
- **AND** `set_preferred_channel_if_unset(customer_id, Platform.MESSENGER)` is called
- **THEN** `preferred_channel` remains `WHATSAPP`

#### Scenario: Auto-detect is a no-op when channel already matches
- **WHEN** `preferred_channel=WHATSAPP` and `preferred_channel_manual=False`
- **AND** `set_preferred_channel_if_unset(customer_id, Platform.WHATSAPP)` is called
- **THEN** no database write occurs

#### Scenario: Staff sets preferred channel — marks as manual
- **WHEN** `CustomerService.update(customer_id, preferred_channel=Platform.INSTAGRAM)` is called
- **THEN** `preferred_channel=INSTAGRAM` and `preferred_channel_manual=True`

#### Scenario: Staff clears preferred channel — re-enables auto-detect
- **WHEN** `CustomerService.update(customer_id, clear_preferred_channel=True)` is called
- **THEN** `preferred_channel=None` and `preferred_channel_manual=False`
