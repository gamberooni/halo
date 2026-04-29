## MODIFIED Requirements

### Requirement: Customer CRUD endpoints
The system SHALL expose the following REST endpoints under `/customers`:

- `GET /customers` — list all customers (active by default; `?include_inactive=true` to include inactive; `?email=` to filter by email)
- `POST /customers` — create a customer; 201 on success, 409 if email already exists
- `GET /customers/{id}` — get by id; 404 if not found
- `PATCH /customers/{id}` — update; accepts optional `preferred_channel: Platform | None` and `clear_preferred_channel: bool`; 404 if not found
- `DELETE /customers/{id}` — soft-deactivate; 404 if not found
- `POST /customers/{id}/reactivate` — reactivate

`CustomerOut` SHALL include `preferred_channel: Platform | None` and `preferred_channel_manual: bool`.

#### Scenario: PATCH sets preferred channel manually
- **WHEN** `PATCH /customers/{id}` is called with `{"preferred_channel": "whatsapp"}`
- **THEN** the response includes `preferred_channel=whatsapp` and `preferred_channel_manual=true`

#### Scenario: PATCH clears preferred channel
- **WHEN** `PATCH /customers/{id}` is called with `{"clear_preferred_channel": true}`
- **THEN** the response includes `preferred_channel=null` and `preferred_channel_manual=false`

#### Scenario: CustomerOut includes preferred_channel fields
- **WHEN** `GET /customers/{id}` is called for a customer with `preferred_channel=INSTAGRAM`
- **THEN** the response body includes `"preferred_channel": "instagram"` and `"preferred_channel_manual": true`
