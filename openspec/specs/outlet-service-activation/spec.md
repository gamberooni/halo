## ADDED Requirements

### Requirement: outlet_services table stores per-outlet service activation
The system SHALL create an `outlet_services` table with columns `outlet_id` (FK → `outlets.id` CASCADE), `service_id` (FK → `services.id` CASCADE), and `is_active` (boolean, default `true`), with a composite primary key `(outlet_id, service_id)`. A missing row means the service is active at that outlet by default (absence = active).

#### Scenario: No row means service is active at outlet
- **WHEN** no `outlet_services` row exists for `(outlet_id="o1", service_id="s1")`
- **THEN** the service is treated as active at outlet `"o1"`

#### Scenario: Row with is_active=false disables service at outlet
- **WHEN** an `outlet_services` row exists with `(outlet_id="o1", service_id="s1", is_active=false)`
- **THEN** service `"s1"` is treated as inactive at outlet `"o1"`

### Requirement: OutletServiceDAO manages outlet service overrides
The system SHALL define an `OutletServiceDAO(@dataclass, session: AsyncSession)` in the outlets or services domain with methods: `list_for_outlet(outlet_id: str) -> list[OutletServiceRow]` (returns all rows for the outlet), `upsert(outlet_id, service_id, is_active) -> OutletServiceRow` (INSERT ON CONFLICT UPDATE).

#### Scenario: Upsert creates row when none exists
- **WHEN** `upsert("o1", "s1", False)` is called with no existing row
- **THEN** a new row is inserted with `is_active=False`

#### Scenario: Upsert updates existing row
- **WHEN** an existing row has `is_active=True` and `upsert("o1", "s1", False)` is called
- **THEN** the row is updated to `is_active=False`

### Requirement: GET /outlets/{outlet_id}/services returns services with outlet overlay
The system SHALL expose `GET /outlets/{outlet_id}/services` (admin or outlet_admin role required). It SHALL return all globally active services, each with an additional `outlet_is_active: bool` field derived from the `outlet_services` row (defaulting to `true` if absent). Globally inactive services SHALL be excluded.

#### Scenario: Service with no override returns outlet_is_active=true
- **WHEN** `GET /outlets/o1/services` is called and service `"s1"` has no `outlet_services` row
- **THEN** the response includes `{ "id": "s1", ..., "outlet_is_active": true }`

#### Scenario: Service with override returns outlet_is_active=false
- **WHEN** an `outlet_services` row `(o1, s1, false)` exists
- **THEN** `GET /outlets/o1/services` returns `{ "id": "s1", ..., "outlet_is_active": false }`

#### Scenario: Globally inactive service excluded
- **WHEN** a service has `services.is_active = false`
- **THEN** it is NOT included in the response for any outlet

### Requirement: PATCH /outlets/{outlet_id}/services/{service_id} sets the outlet overlay
The system SHALL expose `PATCH /outlets/{outlet_id}/services/{service_id}` accepting `{ "is_active": bool }` (admin or outlet_admin role required). It SHALL upsert the `outlet_services` row and return the updated service object with the new `outlet_is_active` value. Attempting to activate a globally inactive service SHALL return HTTP 409.

#### Scenario: Deactivate service at outlet
- **WHEN** `PATCH /outlets/o1/services/s1` is called with `{ "is_active": false }`
- **THEN** the response includes `outlet_is_active: false` and subsequent GET returns the same

#### Scenario: Cannot activate globally inactive service
- **WHEN** `PATCH /outlets/o1/services/s1` is called for a globally inactive service
- **THEN** HTTP 409 is returned with a message explaining the service is globally inactive

### Requirement: OutletServicesPage renders global services with per-outlet toggles
The `OutletServicesPage` at `/outlet/services` SHALL display a table of all globally active services. Each row SHALL show the service name, description, duration, and a toggle switch for `outlet_is_active`. Toggling SHALL immediately call `PATCH /outlets/{outlet_id}/services/{service_id}` and update the UI. A globally inactive service row SHALL be excluded (handled by the API). A loading and error state SHALL be shown while fetching.

#### Scenario: Toggle switches service off at outlet
- **WHEN** the outlet admin clicks the active toggle for a service
- **THEN** the toggle switches to inactive, `PATCH` is called, and the row reflects the new state

#### Scenario: Error state shown on API failure
- **WHEN** the PATCH call fails
- **THEN** the toggle reverts to its previous state and an error toast is shown
