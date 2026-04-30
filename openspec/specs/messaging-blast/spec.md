## ADDED Requirements

### Requirement: Blast domain model represents a bulk messaging operation
The system SHALL define a `Blast` Pydantic `BaseModel` in `booking_agent.domain.blasts.models` with fields: `id: str`, `platform: Platform`, `message_type: Literal["text", "template", "image", "video", "document", "template_media", "interactive", "carousel"]`, `message_body: str | None`, `template_name: str | None`, `template_variables: list[str]`, `media_url: str | None`, `media_id: str | None`, `buttons: list[dict] | None`, `cards: list[dict] | None`, `filter_criteria: dict`, `status: BlastStatus`, `recipient_count: int`, `sent_count: int`, `failed_count: int`, `skipped_count: int`, `created_by: str`, `created_at: datetime`, `updated_at: datetime`. `BlastStatus` SHALL be a `str` enum with values `draft`, `pending`, `sending`, `complete`, `failed`. The model SHALL expose a `new(platform, message_type, *, message_body, template_name, template_variables, media_url, media_id, buttons, cards, filter_criteria, created_by, draft)` classmethod that sets `status=draft` when `draft=True` else `status=pending`.

#### Scenario: Create text blast
- **WHEN** `Blast.new(platform=MESSENGER, message_type="text", message_body="Hello!", draft=False, ...)` is called
- **THEN** a `Blast` with a unique id, `status=pending`, `recipient_count=0`, `sent_count=0`, `failed_count=0`, `skipped_count=0` is returned

#### Scenario: Create draft blast
- **WHEN** `Blast.new(platform=WHATSAPP, message_type="template", ..., draft=True)` is called
- **THEN** a `Blast` with `status=draft` is returned

#### Scenario: Create template blast
- **WHEN** `Blast.new(platform=WHATSAPP, message_type="template", template_name="booking_confirmation", template_variables=["Jane", "Haircut", "May 15"], ...)` is called
- **THEN** a `Blast` with `template_name` and `template_variables` populated is returned

#### Scenario: Create image blast
- **WHEN** `Blast.new(platform=INSTAGRAM, message_type="image", media_url="https://...", media_id="mid123", ...)` is called
- **THEN** a `Blast` with `media_url` and `media_id` populated and all other media fields `None` is returned

### Requirement: BlastRecipient tracks per-customer delivery and engagement status
The system SHALL define a `BlastRecipient` Pydantic `BaseModel` in `booking_agent.domain.blasts.models` with fields: `id: str`, `blast_id: str`, `customer_id: str`, `platform_conversation_id: str`, `source: Literal["filter", "manual"]`, `status: RecipientStatus`, `error: str | None`, `sent_at: datetime | None`, `meta_message_id: str | None`, `delivery_status: DeliveryStatus | None`, `delivered_at: datetime | None`, `read_at: datetime | None`. `RecipientStatus` SHALL be a `str` enum with values `pending`, `sent`, `failed`, `skipped`. `DeliveryStatus` SHALL be a `str` enum with values `pending`, `delivered`, `read`.

#### Scenario: Recipient starts as pending
- **WHEN** `BlastRecipient.new(blast_id, customer_id, platform_conversation_id, source)` is called
- **THEN** a recipient with `status=pending`, `error=None`, `sent_at=None`, `meta_message_id=None`, `delivery_status=None` is returned

#### Scenario: Opted-out recipient is skipped
- **WHEN** a customer is opted out and included in the manual list for a blast
- **THEN** `BlastRecipient.new(..., status=skipped, error="opted_out")` represents that recipient

### Requirement: BlastOptOut tracks per-platform opt-out state
The system SHALL define a `BlastOptOut` Pydantic `BaseModel` in `booking_agent.domain.blasts.models` with fields: `id: str`, `customer_id: str`, `platform: Platform`, `opted_out_at: datetime`, `created_at: datetime`. The model SHALL expose a `new(customer_id, platform)` classmethod.

#### Scenario: Create opt-out
- **WHEN** `BlastOptOut.new(customer_id="c1", platform=WHATSAPP)` is called
- **THEN** a `BlastOptOut` with a unique id and `opted_out_at` set to the current time is returned

### Requirement: BlastDAO, BlastRecipientDAO, and OptOutDAO persist blast data
The system SHALL define:
- `BlastDAO(@dataclass)` with methods: `create(blast) -> Blast`, `get_by_id(id) -> Blast | None`, `list_all(limit: int = 50, status_filter: BlastStatus | None = None) -> list[Blast]`, `update_counts(blast_id, sent_count, failed_count, skipped_count, status) -> None`, `update_blast(blast_id, **fields) -> Blast`, `update_status(blast_id, status) -> None`
- `BlastRecipientDAO(@dataclass)` with methods: `bulk_create(recipients: list[BlastRecipient]) -> None`, `list_by_blast(blast_id) -> list[BlastRecipient]`, `update_status(recipient_id, status, error, sent_at) -> None`, `update_delivery(recipient_id, delivery_status, delivered_at, read_at) -> None`, `get_by_meta_message_id(meta_message_id) -> BlastRecipient | None`
- `OptOutDAO(@dataclass)` with methods: `create(opt_out) -> BlastOptOut`, `get(customer_id, platform) -> BlastOptOut | None`, `list_by_customer(customer_id) -> list[BlastOptOut]`, `delete(customer_id, platform) -> bool`

#### Scenario: Bulk create recipients
- **WHEN** `BlastRecipientDAO.bulk_create([r1, r2, r3])` is called
- **THEN** all three recipient rows are inserted in a single transaction

#### Scenario: Update recipient to sent with meta_message_id
- **WHEN** `update_status(recipient_id, status=sent, error=None, sent_at=now)` is called and the dispatch step stores `meta_message_id="wamid.xxx"`
- **THEN** the recipient row reflects `status=sent`, `sent_at`, and `meta_message_id`

#### Scenario: Update delivery status on webhook
- **WHEN** `update_delivery(recipient_id, delivery_status=delivered, delivered_at=now, read_at=None)` is called
- **THEN** the recipient row reflects `delivery_status=delivered` and `delivered_at`

#### Scenario: Lookup recipient by message ID
- **WHEN** `get_by_meta_message_id("wamid.abc123")` is called
- **THEN** the matching `BlastRecipient` is returned, or `None` if not found

### Requirement: BlastService orchestrates blast creation, draft management, and recipient resolution
The system SHALL define `BlastService(@dataclass)` in `booking_agent.domain.blasts.service` with methods:
- `create_blast(platform, message_type, ..., manual_customer_ids, created_by, draft: bool = False) -> tuple[Blast, list[str]]` — resolves recipients (excluding opt-outs), persists blast + recipients, returns blast and warning list
- `update_draft(blast_id, **fields) -> Blast` — validates `status=draft`, updates fields, re-resolves recipients if filter or manual list changed
- `send_draft(blast_id) -> Blast` — validates `status=draft`, transitions to `pending`

The `create_blast` method SHALL:
1. Resolve filter recipients: query customers matching `filter_criteria` (platform conversations, optional `service_id`, optional `booked_after`, optional `booked_before`)
2. Exclude customers with an active opt-out for the given platform
3. Merge manual `customer_id` additions; deduplicate by `customer_id` (`source=filter` wins over `source=manual`)
4. Validate that every resolved customer has a `platform_conversation_id` for the selected platform — collect exclusion warnings
5. Insert `Blast` with `status=draft` or `status=pending` and `recipient_count = len(all_recipients)`
6. Bulk-insert `BlastRecipient` rows: valid recipients with `status=pending`; opted-out recipients with `status=skipped, error="opted_out"`
7. Return persisted `Blast` and any exclusion warnings

#### Scenario: Filter resolves platform customers
- **WHEN** `create_blast(platform=WHATSAPP, filter_criteria={"platform": "whatsapp"}, ...)` is called and 5 customers have WhatsApp conversations
- **THEN** a `Blast` with `recipient_count=5` is returned

#### Scenario: Deduplication removes overlap
- **WHEN** filter returns customers [A, B, C] and manual_customer_ids=[B, D]
- **THEN** `recipient_count=4` (A, B, C, D — B deduplicated)

#### Scenario: Customer without platform conversation excluded with warning
- **WHEN** a customer has no WhatsApp conversation and is in `manual_customer_ids` for a WHATSAPP blast
- **THEN** that customer is excluded from `BlastRecipient` rows and a warning string is returned

#### Scenario: Opted-out customer produces skipped recipient
- **WHEN** a customer is opted out of WHATSAPP and appears in the recipient list
- **THEN** a `BlastRecipient` with `status=skipped, error="opted_out"` is inserted and `skipped_count` increments

#### Scenario: Draft can be updated
- **WHEN** `update_draft(blast_id, message_body="New text")` is called on a `draft` blast
- **THEN** the blast's `message_body` is updated and the updated blast is returned

#### Scenario: Non-draft blast cannot be updated
- **WHEN** `update_draft(blast_id, ...)` is called on a `pending` blast
- **THEN** a `ValueError` is raised

### Requirement: Blast dispatch uses DBOS for durable per-recipient delivery
The system SHALL define `dispatch_blast_workflow(blast_id: str)` decorated with `@DBOS.workflow()` and `_send_recipient_step(recipient_id, blast_id, ...)` decorated with `@DBOS.step()` in `booking_agent.domain.blasts._dispatch`. The workflow SHALL:
1. Set `blast.status = sending`
2. Fetch all `pending` recipients for the blast
3. For each recipient, call `_send_recipient_step()`; sleep `1.0 / settings.meta.blast_messages_per_second` between steps
4. After all recipients: call `BlastDAO.update_counts(sent_count, failed_count, skipped_count, status=complete)`

Each step SHALL:
- Call `MetaClient.send_blast_message()` with the blast's message type and rich media fields
- On success: store `meta_message_id` (from API response), call `update_status(status=sent, sent_at=now)`
- On `MetaClientError`: call `update_status(status=failed, error=str(e))`

If the process crashes mid-dispatch, DBOS SHALL resume the workflow from the last incomplete step on restart. Already-completed steps SHALL NOT be re-executed.

#### Scenario: Successful dispatch
- **WHEN** a blast with 3 pending recipients is dispatched and all sends succeed
- **THEN** all recipients are `sent`, blast `status=complete`, `sent_count=3`, `failed_count=0`

#### Scenario: Partial failure
- **WHEN** a blast with 3 recipients is dispatched and one `MetaClientError` occurs on the second recipient
- **THEN** recipient 2 is `failed`, recipients 1 and 3 are `sent`, blast `status=complete`, `sent_count=2`, `failed_count=1`

#### Scenario: WhatsApp template dispatch
- **WHEN** a WHATSAPP blast with `message_type=template` is dispatched
- **THEN** `MetaClient.send_blast_message()` routes to `send_whatsapp_template()` with the template name and variable list

#### Scenario: Crash recovery
- **WHEN** the server process crashes after step 1 of 3 completes
- **THEN** on restart, DBOS resumes the workflow at step 2; recipient 1 is not re-sent

#### Scenario: Rate limit sleep derived from settings
- **WHEN** `settings.meta.blast_messages_per_second = 10`
- **THEN** the dispatch loop sleeps `0.1s` between each step (not the hardcoded `0.05s`)
