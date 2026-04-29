## ADDED Requirements

### Requirement: Customer insights panel shows preferred channel badge
The customer detail Sheet in the admin SPA SHALL display a **Preferred Channel** row in the insights section. The row SHALL show:
- A platform badge (WhatsApp / Messenger / Instagram) when `preferred_channel` is set, or "Not set" when `null`
- A "(manual)" label when `preferred_channel_manual=true`
- An **Edit** icon that opens an inline dropdown to change the preferred channel (options: WhatsApp, Messenger, Instagram, Clear)
- When "Clear" is selected, `PATCH /customers/{id}` is called with `clear_preferred_channel=true`
- When a platform is selected, `PATCH /customers/{id}` is called with `preferred_channel=<platform>`

#### Scenario: Badge shows auto-detected channel
- **WHEN** a customer has `preferred_channel=whatsapp` and `preferred_channel_manual=false`
- **THEN** a WhatsApp badge is shown without the "(manual)" label

#### Scenario: Badge shows manual channel with label
- **WHEN** a customer has `preferred_channel=instagram` and `preferred_channel_manual=true`
- **THEN** an Instagram badge is shown with "(manual)" label

#### Scenario: Clear resets to auto-detect
- **WHEN** staff selects "Clear" from the preferred channel dropdown
- **THEN** `PATCH /customers/{id}` is called with `clear_preferred_channel=true` and the badge updates to "Not set"
