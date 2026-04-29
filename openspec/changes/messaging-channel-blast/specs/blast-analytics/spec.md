## ADDED Requirements

### Requirement: BlastRecipient stores Meta message ID for delivery correlation
The system SHALL store the `message_id` returned by the Meta Graph API on each successful blast send. `BlastRecipient` SHALL have the field `meta_message_id: str | None` (initially `None`, set to the API-returned `message_id` string after a successful send). The `_send_recipient_step` DBOS step SHALL extract `message_id` from the API response and persist it alongside `status=sent`.

#### Scenario: meta_message_id stored on success
- **WHEN** `send_blast_message()` returns `{"messages": [{"id": "wamid.abc123"}]}`
- **THEN** `BlastRecipient.meta_message_id` is set to `"wamid.abc123"` in the same status update write

#### Scenario: meta_message_id remains None on failure
- **WHEN** `send_blast_message()` raises `MetaClientError`
- **THEN** `BlastRecipient.meta_message_id` remains `None` and `status=failed`

### Requirement: BlastRecipient tracks delivery and read receipt state
The system SHALL add the following fields to `BlastRecipient`:
- `delivery_status: DeliveryStatus | None` — `None` until a webhook status event is received; values: `delivered`, `read`
- `delivered_at: datetime | None` — set when `status: delivered` (or `status: read` if not already delivered)
- `read_at: datetime | None` — set when `status: read`

`DeliveryStatus` SHALL be a `str` enum with values `delivered`, `read`.

A `read` event implies `delivered`: if `delivered_at` is not set when a `read` event arrives, it SHALL be set to the same timestamp as `read_at`.

#### Scenario: delivered event sets delivery_status and delivered_at
- **WHEN** a Meta webhook `status: delivered` event arrives for a `blast_recipient`
- **THEN** `delivery_status=delivered` and `delivered_at` are set; `read_at` remains `None`

#### Scenario: read event sets delivery_status, read_at, and delivered_at if not set
- **WHEN** a Meta webhook `status: read` event arrives and `delivered_at` is `None`
- **THEN** `delivery_status=read`, `read_at` is set, and `delivered_at` is also set to the same value

#### Scenario: read event does not overwrite delivered_at if already set
- **WHEN** a `status: read` event arrives and `delivered_at` is already set
- **THEN** `delivery_status=read`, `read_at` is set, and `delivered_at` is unchanged

### Requirement: BlastRecipientDAO provides lookup by meta_message_id
The system SHALL add `get_by_meta_message_id(meta_message_id: str) -> BlastRecipient | None` to `BlastRecipientDAO`. This method enables the webhook handler to correlate inbound status events with blast recipients.

#### Scenario: Lookup finds matching recipient
- **WHEN** `get_by_meta_message_id("wamid.abc123")` is called and a recipient with that ID exists
- **THEN** the `BlastRecipient` is returned

#### Scenario: Lookup returns None for unknown ID
- **WHEN** `get_by_meta_message_id("wamid.unknown")` is called
- **THEN** `None` is returned

### Requirement: BlastDetailOut includes analytics summary
The `GET /blasts/{id}` response SHALL include an `analytics` object computed from the `blast_recipients` table:
```
{
  "sent_count": int,
  "delivered_count": int,
  "read_count": int,
  "failed_count": int,
  "skipped_count": int,
  "delivered_pct": float,   // delivered_count / sent_count * 100, rounded to 1dp; 0 if sent_count=0
  "read_pct": float         // read_count / sent_count * 100, rounded to 1dp; 0 if sent_count=0
}
```
`delivered_count` = count of recipients where `delivery_status` is `delivered` or `read`.
`read_count` = count of recipients where `delivery_status` is `read`.

#### Scenario: Analytics computed correctly
- **WHEN** a blast has 10 sent recipients, 7 delivered, 4 read, 1 failed, 0 skipped
- **THEN** the analytics object returns `delivered_count=7, delivered_pct=70.0, read_count=4, read_pct=40.0`

#### Scenario: No sends yet returns zero percentages
- **WHEN** a blast has `sent_count=0`
- **THEN** `delivered_pct=0.0` and `read_pct=0.0` (no division by zero)

### Requirement: Blast detail view in admin UI shows analytics summary bar
The blast detail Sheet SHALL display an analytics summary bar above the recipient table with the following metrics:
- **Sent**: N (total sent recipients, with link to filter to sent rows)
- **Delivered**: N (X%) — colour-coded green
- **Read**: N (X%) — colour-coded teal/blue
- **Failed**: N — colour-coded red
- **Skipped**: N — colour-coded grey

The summary bar SHALL update in real-time if the Sheet is open while a blast is in `sending` status (poll `GET /blasts/{id}` every 5 seconds while `status=sending`).

#### Scenario: Analytics bar shows live progress
- **WHEN** a blast is in `sending` status and the detail Sheet is open
- **THEN** the summary bar re-fetches every 5 seconds and updates sent/delivered/read counts without closing the Sheet

#### Scenario: Analytics bar shows final state for complete blast
- **WHEN** a blast has `status=complete`
- **THEN** polling stops and the analytics bar shows the final counts
