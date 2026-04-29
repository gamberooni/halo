## 1. Database Migration

- [x] 1.1 Create Alembic migration: add `preferred_channel` nullable varchar column to `customers` table
- [x] 1.2 In same migration: add `preferred_channel_manual` boolean column (NOT NULL, server_default=False) to `customers` table
- [x] 1.3 Run `uv run alembic upgrade head` and verify migration applies cleanly with existing rows getting `preferred_channel=NULL` and `preferred_channel_manual=false`

## 2. Backend: Domain Model

- [x] 2.1 Add `preferred_channel: Platform | None = None` field to `Customer` Pydantic model in `src/booking_agent/domain/customers/models.py`
- [x] 2.2 Add `preferred_channel_manual: bool = False` field to `Customer` model
- [x] 2.3 Update `Customer.new()` classmethod to include both new fields with defaults
- [x] 2.4 Add `preferred_channel` and `preferred_channel_manual` mapped columns to the `CustomerRow` ORM model in `src/booking_agent/infrastructure/orm.py`

## 3. Backend: CustomerService

- [x] 3.1 Add `set_preferred_channel_if_unset(customer_id: str, platform: Platform) -> None` to `CustomerService` — check `preferred_channel_manual`; if `False` and `preferred_channel != platform`, update via DAO
- [x] 3.2 Extend `CustomerService.update()` to accept `preferred_channel: Platform | None = _UNSET` and `clear_preferred_channel: bool = False`
- [x] 3.3 In `update()`: if `preferred_channel` provided, set it and set `preferred_channel_manual=True`; if `clear_preferred_channel=True`, set `preferred_channel=None` and `preferred_channel_manual=False`
- [x] 3.4 Verify `set_preferred_channel_if_unset` is a no-op when `preferred_channel_manual=True`
- [x] 3.5 Verify `set_preferred_channel_if_unset` is a no-op when `preferred_channel` already matches `platform`

## 4. Backend: API Models and Route

- [x] 4.1 Add `preferred_channel: Platform | None` and `preferred_channel_manual: bool` to `CustomerOut` in `src/booking_agent/api/models/customers.py`
- [x] 4.2 Add `preferred_channel: Platform | None = None` and `clear_preferred_channel: bool = False` to `CustomerUpdate`
- [x] 4.3 Update `PATCH /customers/{id}` route handler in `src/booking_agent/api/routes/customers.py` to pass `preferred_channel` and `clear_preferred_channel` to `CustomerService.update()`

## 5. Backend: Webhook Integration

- [x] 5.1 In `src/booking_agent/integrations/meta/webhook.py`, after `CustomerService.get_or_create()` resolves the customer, call `CustomerService.set_preferred_channel_if_unset(customer.id, platform)`
- [x] 5.2 Wrap the call in try/except — log failures but do not block message processing

## 6. Frontend: Customer Insights Panel

- [x] 6.1 Add `preferred_channel` and `preferred_channel_manual` to the customer type in `frontend/src/types/`
- [x] 6.2 In the customer detail Sheet in `CustomersPage.tsx`, add a "Preferred Channel" row in the insights section
- [x] 6.3 Render a platform badge (WhatsApp / Messenger / Instagram) when `preferred_channel` is set; "Not set" when null
- [x] 6.4 Append "(manual)" label when `preferred_channel_manual=true`
- [x] 6.5 Add Edit icon next to the badge; clicking it opens an inline dropdown with options: WhatsApp, Messenger, Instagram, Clear
- [x] 6.6 On platform selection: call `PATCH /customers/{id}` with `{ preferred_channel: "<platform>" }`, update local state on success
- [x] 6.7 On "Clear" selection: call `PATCH /customers/{id}` with `{ clear_preferred_channel: true }`, update local state to show "Not set"

## 7. Appointment Notification Routing

- [x] 7.1 In `src/booking_agent/api/routes/appointments.py`, update the appointment update notification logic: look up `customer.preferred_channel` first; if set, use it as the platform for the notification; if `None`, fall back to the customer's most recent conversation platform

## 8. Verification

- [x] 8.1 Verify migration adds both columns with correct defaults on existing rows
- [x] 8.2 Verify `set_preferred_channel_if_unset` sets channel on first inbound WhatsApp message
- [x] 8.3 Verify `set_preferred_channel_if_unset` does not overwrite a manually-set channel
- [x] 8.4 Verify `PATCH /customers/{id}` with `preferred_channel` sets `preferred_channel_manual=true` in response
- [x] 8.5 Verify `PATCH /customers/{id}` with `clear_preferred_channel=true` returns `preferred_channel=null` and `preferred_channel_manual=false`
- [x] 8.6 Verify `GET /customers/{id}` response includes `preferred_channel` and `preferred_channel_manual`
- [x] 8.7 Verify customer detail Sheet shows correct badge and "(manual)" label
- [x] 8.8 Verify selecting "Clear" in the UI resets badge to "Not set"
- [x] 8.9 Verify appointment update notification uses `preferred_channel` when set, falls back to most recent conversation when `None`
