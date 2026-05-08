## ADDED Requirements

### Requirement: Outlet context provides selected outlet to scoped pages
The system SHALL provide an `OutletContext` (React context) that stores `selectedOutletId: string | null` and `setSelectedOutletId: (id: string) => void`. All `/outlet/*` pages SHALL consume this context to scope their API calls. The context SHALL be initialised from the first entry in `auth.outlet_ids` on mount; for `admin` users entering the outlet view, it SHALL default to the outlet they navigated into.

#### Scenario: Context initialises to first outlet on mount
- **WHEN** an `outlet_admin` with `outlet_ids = ["o1", "o2"]` loads the outlet view
- **THEN** `selectedOutletId` is `"o1"` initially

#### Scenario: Admin entering outlet view gets that outlet as context
- **WHEN** an `admin` navigates to `/outlet/appointments` for outlet `"o1"`
- **THEN** `selectedOutletId` is `"o1"`

### Requirement: Outlet appointments page shows only the selected outlet's appointments
The outlet appointments page at `/outlet/appointments` SHALL render `AppointmentsPage` fetching from `GET /outlets/{outlet_id}/appointments`. Creating, editing, and cancelling appointments SHALL be available (not read-only).

#### Scenario: Appointments filtered to selected outlet
- **WHEN** `selectedOutletId = "o1"` and the appointments page loads
- **THEN** only appointments whose assigned employee belongs to outlet `"o1"` are shown

#### Scenario: New appointment assigns to outlet-scoped employee
- **WHEN** the outlet admin creates a new appointment
- **THEN** only employees belonging to the selected outlet are available in the employee selector

### Requirement: Outlet employees page shows only the selected outlet's employees
The outlet employees page at `/outlet/employees` SHALL render `EmployeesPage` fetching from `GET /outlets/{outlet_id}/employees`. The "Outlets" column SHALL be hidden (redundant in the outlet context). The outlet admin SHALL be able to view employee details and leave records but SHALL NOT be able to change outlet assignments.

#### Scenario: Only outlet employees shown
- **WHEN** the outlet employees page loads with `selectedOutletId = "o1"`
- **THEN** only employees with `outlet_ids` containing `"o1"` are displayed

#### Scenario: Outlet column hidden in outlet view
- **WHEN** the employees table renders in the outlet view
- **THEN** the "Outlets" column is not present

### Requirement: Outlet services page shows global services with outlet-level toggle
The outlet services page at `/outlet/services` SHALL fetch services from `GET /outlets/{outlet_id}/services` and render each service with a toggle for its outlet-level `is_active` status. Global service name, description, and duration SHALL be read-only. Calling `PATCH /outlets/{outlet_id}/services/{service_id}` with `{ "is_active": bool }` SHALL update the overlay. A globally inactive service SHALL appear greyed out and its toggle SHALL be disabled.

#### Scenario: Service enabled at outlet level
- **WHEN** the outlet admin toggles a service from inactive to active
- **THEN** `PATCH /outlets/{outlet_id}/services/{service_id}` is called with `{ "is_active": true }` and the toggle reflects the new state

#### Scenario: Globally inactive service cannot be activated at outlet level
- **WHEN** a service has `services.is_active = false` globally
- **THEN** the outlet toggle is disabled and the row is visually greyed out

### Requirement: Outlet customers page shows only the selected outlet's customers
The outlet customers page at `/outlet/customers` SHALL fetch from `GET /outlets/{outlet_id}/customers`. The full customer detail sheet (AI insights, notes, chat history, preferred channel) SHALL remain available.

#### Scenario: Customers filtered to outlet
- **WHEN** the outlet customers page loads
- **THEN** only customers who have had appointments at the selected outlet are shown

### Requirement: Outlet availability page scopes to outlet employees and rules
The outlet availability page at `/outlet/availability` SHALL render `AvailabilityPage` with `outlet_id = selectedOutletId`. The employee filter SHALL only list employees belonging to the selected outlet. The calendar tab SHALL pass `outlet_id` to the calendar API so outlet closures appear.

#### Scenario: Availability employee filter scoped to outlet
- **WHEN** the outlet availability page loads
- **THEN** the employee filter dropdown only lists employees assigned to the selected outlet

### Requirement: Outlet live queue page shows only the selected outlet's queue
The outlet live queue page at `/outlet/live-queue` SHALL fetch conversations from `GET /outlets/{outlet_id}/conversations`. The takeover panel SHALL remain fully functional.

#### Scenario: Live queue filtered to outlet
- **WHEN** the outlet live queue page loads with `selectedOutletId = "o1"`
- **THEN** only conversations associated with outlet `"o1"` are displayed, fetched from `GET /outlets/o1/conversations`
