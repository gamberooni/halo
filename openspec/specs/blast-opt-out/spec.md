## ADDED Requirements

### Requirement: Per-platform opt-out model tracks customer consent state
The system SHALL define a `BlastOptOut` Pydantic `BaseModel` in `booking_agent.domain.blasts.models` representing a customer's opt-out from blast messages on a specific platform. The model SHALL have fields: `id: str`, `customer_id: str`, `platform: Platform`, `opted_out_at: datetime`, `created_at: datetime`. The model SHALL expose a `new(customer_id, platform)` classmethod.

The corresponding ORM model `BlastOptOutRow` SHALL be persisted to the `blast_opt_outs` table with a unique constraint on `(customer_id, platform)`.

#### Scenario: Create opt-out record
- **WHEN** `BlastOptOut.new(customer_id="c1", platform=WHATSAPP)` is called
- **THEN** a `BlastOptOut` with a unique id and `opted_out_at` set to the current UTC time is returned

#### Scenario: Unique constraint prevents duplicate opt-outs
- **WHEN** `OptOutDAO.create()` is called for a customer and platform that already has an opt-out record
- **THEN** the existing record is returned (upsert semantics) and no error is raised

### Requirement: OptOutDAO persists and queries opt-out records
The system SHALL define `OptOutDAO(@dataclass)` in `booking_agent.domain.blasts.dao` with methods:
- `create(opt_out: BlastOptOut) -> BlastOptOut` — insert or upsert on `(customer_id, platform)` conflict
- `get(customer_id: str, platform: Platform) -> BlastOptOut | None`
- `list_by_customer(customer_id: str) -> list[BlastOptOut]` — returns all platforms the customer has opted out of
- `delete(customer_id: str, platform: Platform) -> bool` — returns `True` if deleted, `False` if no record existed

#### Scenario: Get existing opt-out
- **WHEN** `get(customer_id="c1", platform=WHATSAPP)` is called and a record exists
- **THEN** the `BlastOptOut` record is returned

#### Scenario: Get non-existent opt-out
- **WHEN** `get(customer_id="c1", platform=MESSENGER)` is called and no record exists
- **THEN** `None` is returned

#### Scenario: Delete opt-out returns True
- **WHEN** `delete(customer_id="c1", platform=WHATSAPP)` is called and a record exists
- **THEN** the record is removed and `True` is returned

#### Scenario: Delete non-existent opt-out returns False
- **WHEN** `delete(customer_id="c1", platform=WHATSAPP)` is called and no record exists
- **THEN** `False` is returned

### Requirement: BlastService excludes opted-out customers during recipient resolution
The system SHALL ensure that any customer with an active `blast_opt_outs` record for the blast's platform is excluded from `BlastRecipient` rows with `status=pending`. Opted-out customers SHALL still appear in `BlastRecipient` with `status=skipped` and `error="opted_out"` to preserve the audit trail. The `Blast.skipped_count` SHALL equal the number of skipped recipients.

#### Scenario: Opted-out customer is skipped
- **WHEN** `create_blast(platform=WHATSAPP, ...)` is called and customer C is opted out of WhatsApp
- **THEN** a `BlastRecipient` for C is inserted with `status=skipped, error="opted_out"` and `Blast.skipped_count=1`

#### Scenario: Opted-out customer in manual list is skipped
- **WHEN** a customer is hand-picked in the freeform list but has an active opt-out for the blast platform
- **THEN** they are included as a skipped recipient, not excluded silently

#### Scenario: Opt-out on different platform does not affect blast
- **WHEN** customer C is opted out of WHATSAPP but the blast is for MESSENGER
- **THEN** customer C is included as a normal `pending` recipient if they have a Messenger conversation

### Requirement: Inbound opt-out keywords are processed before agent routing
The system SHALL check inbound message text for opt-out keywords as the first step in message handling, before any agent routing or conversation creation logic. The keyword check SHALL be case-insensitive and SHALL strip leading/trailing whitespace.

Opt-out keywords: "STOP", "Unsubscribe", "Berhenti", "Opt out"
Re-subscribe keywords: "START", "Subscribe", "Langgan"

When an opt-out keyword is detected:
1. `OptOutDAO.create()` is called — idempotent
2. A reply is sent via `MetaClient`: "You have been unsubscribed from broadcast messages on this channel. Reply START to re-subscribe."
3. Message processing halts — no agent invocation, no conversation update

When a re-subscribe keyword is detected:
1. `OptOutDAO.delete()` is called — no error if not opted out
2. A reply is sent via `MetaClient`: "You are now re-subscribed to broadcast messages on this channel."
3. Message processing halts

#### Scenario: Opt-out keyword halts agent processing
- **WHEN** an inbound message is exactly "STOP"
- **THEN** opt-out is recorded, confirmation reply sent, and the agent pipeline is NOT invoked

#### Scenario: Re-subscribe clears opt-out
- **WHEN** an inbound message is "START" and the customer has an active opt-out
- **THEN** the opt-out is cleared and confirmation reply sent

#### Scenario: Partial match is not an opt-out
- **WHEN** an inbound message is "Please stop making noise"
- **THEN** opt-out logic is NOT triggered (full-text match only, not substring)

### Requirement: Admin can view and clear customer opt-outs from the customer detail page
The customer detail Sheet in the admin dashboard SHALL include a "Blast Opt-outs" section listing all platforms where the customer is opted out. Each entry SHALL have a "Clear opt-out" button.

#### Scenario: Opted-out platforms listed
- **WHEN** customer C is opted out of WhatsApp and Messenger
- **THEN** the customer detail Sheet shows two opt-out entries: "WhatsApp" and "Messenger", each with a "Clear opt-out" button

#### Scenario: No opt-outs shows empty state
- **WHEN** customer C has no active opt-outs
- **THEN** the "Blast Opt-outs" section shows "No active opt-outs"

#### Scenario: Clear opt-out removes entry
- **WHEN** staff clicks "Clear opt-out" for WhatsApp on customer C
- **THEN** `DELETE /customers/{id}/opt-out?platform=whatsapp` is called; on 204 the entry disappears from the list
