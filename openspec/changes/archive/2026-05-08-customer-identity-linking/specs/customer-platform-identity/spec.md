## ADDED Requirements

### Requirement: Customer model stores explicit platform identity fields
The `Customer` domain model SHALL gain three new optional fields: `whatsapp_id: str | None`, `messenger_id: str | None`, `instagram_id: str | None`. All three default to `None`. The `Customer.new()` classmethod SHALL accept corresponding keyword arguments (`whatsapp_id`, `messenger_id`, `instagram_id`), all defaulting to `None`. The `to_orm()` method SHALL map these fields to the ORM.

#### Scenario: Customer created with WhatsApp ID
- **WHEN** `Customer.new("Maria", "maria@example.com", whatsapp_id="551199999999")` is called
- **THEN** the resulting Customer has `whatsapp_id="551199999999"`, `messenger_id=None`, `instagram_id=None`

#### Scenario: Customer created without platform IDs
- **WHEN** `Customer.new("Bob", "bob@example.com")` is called without platform ID args
- **THEN** the resulting Customer has all three platform IDs as `None`

### Requirement: Platform identity columns exist in the customers database table
The `customers` table SHALL gain three new nullable indexed columns: `whatsapp_id TEXT`, `messenger_id TEXT`, `instagram_id TEXT`. Each column SHALL have a B-tree index for efficient lookup. There is no uniqueness constraint — the same WhatsApp ID theoretically appearing on multiple records is handled at the application layer (link resolution).

#### Scenario: Migration adds columns with indexes
- **WHEN** the Alembic migration is applied
- **THEN** the `customers` table has `whatsapp_id`, `messenger_id`, and `instagram_id` columns, each with an index

### Requirement: Meta webhook handler populates platform identity on customer creation
When the Meta webhook handler creates a customer for a WhatsApp, Messenger, or Instagram message, the handler SHALL populate the corresponding platform ID field (`whatsapp_id`, `messenger_id`, or `instagram_id`) with the sender's platform identifier. This SHALL occur in `_get_or_create_meta_customer()`.

#### Scenario: WhatsApp user gets whatsapp_id set
- **WHEN** a WhatsApp webhook event arrives from sender "551234567890" for a new customer
- **THEN** the created customer has `whatsapp_id = "551234567890"`

#### Scenario: Messenger user gets messenger_id set
- **WHEN** a Messenger webhook event arrives from sender "123456789" for a new customer
- **THEN** the created customer has `messenger_id = "123456789"`

#### Scenario: Existing Meta customer gets platform ID on re-contact
- **WHEN** a WhatsApp user re-contacts and their existing customer record has `whatsapp_id = None`
- **THEN** `whatsapp_id` is updated to the sender's ID on the existing record

### Requirement: Web chat registration stores no platform identity
The web chat `EmailGate` registration flow SHALL NOT set any platform identity fields, as web users are identified by email alone (no external platform ID). Web-created customers SHALL have all three platform ID fields as `None`.

#### Scenario: Web customer has no platform IDs
- **WHEN** a user registers via the web chat EmailGate with name and email
- **THEN** the created customer has `whatsapp_id=None`, `messenger_id=None`, `instagram_id=None`
