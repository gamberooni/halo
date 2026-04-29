## Why

The customer insights panel shows visit patterns, preferred services, and pain points — but not which messaging channel the customer prefers. Staff have to guess whether to follow up via WhatsApp, Messenger, or Instagram, and there is no automatic routing logic. Adding a preferred channel field (auto-detected from the customer's last inbound message, with a manual override) gives both staff and the agent a reliable channel to use for outreach.

## What Changes

- Add `preferred_channel: Platform | None` field to the `Customer` domain model and ORM
- Auto-detect preferred channel: when a new inbound message arrives on any Meta platform, update `preferred_channel` on the customer record if it differs
- Allow staff to manually set or override preferred channel via `PATCH /customers/{id}`
- Surface preferred channel in the customer insights panel as a labeled badge (WhatsApp / Messenger / Instagram / Web / Not set)
- Add `preferred_channel` to `CustomerOut` API response model
- Use `preferred_channel` as the default routing hint for blast recipient selection and for the appointment update notification

## Capabilities

### New Capabilities

- `customer-preferred-channel`: Preferred messaging channel on the customer profile. Auto-detected from inbound Meta webhooks, manually overridable by staff. Exposed on the customer model, API, and insights panel.

### Modified Capabilities

- `customer-management`: `Customer` model and DAO gain `preferred_channel: Platform | None`. `CustomerService.update()` accepts `preferred_channel`. `CustomerDAO` persists the new field.
- `http-api`: `PATCH /customers/{id}` gains `preferred_channel` field. `CustomerOut` includes `preferred_channel`.
- `admin-dashboard`: Customer insights panel shows a preferred channel badge. Customer detail Sheet allows staff to change preferred channel via dropdown.
- `meta-webhook`: Inbound webhook handler updates `customer.preferred_channel` on each message if not already set or if staff has not manually overridden it.

## Impact

- **Backend models**: `preferred_channel: Platform | None` added to `Customer` domain model and ORM
- **Backend service**: `CustomerService.update()` accepts `preferred_channel`
- **Backend API models**: `CustomerOut` and `CustomerUpdate` gain `preferred_channel`
- **Backend webhook**: `src/booking_agent/integrations/meta/webhook.py` — update preferred channel on inbound message
- **Frontend**: Customer insights panel in `CustomersPage.tsx` — preferred channel badge and edit control
- **Database**: Alembic migration to add `preferred_channel` nullable column to `customers` table
