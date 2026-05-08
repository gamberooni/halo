## ADDED Requirements

### Requirement: Staff view shows only the logged-in employee's appointments
The staff appointments page at `/staff/appointments` SHALL render the appointments calendar and table filtered to `employee_id = auth.user.employee_id`. The employee filter dropdown SHALL be hidden (the scope is fixed). Creating new appointments, editing appointments, and cancelling appointments SHALL be available.

#### Scenario: Staff sees only their own appointments
- **WHEN** a `staff` user with `employee_id = "e1"` loads `/staff/appointments`
- **THEN** only appointments where `employee_id = "e1"` are displayed

#### Scenario: Employee filter not shown in staff view
- **WHEN** the appointments page renders in the staff view
- **THEN** the employee multi-select filter is not rendered

#### Scenario: Staff cannot view other employees' appointments
- **WHEN** a `staff` user manually appends `?employee_id=other-id` to the URL
- **THEN** the filter is ignored and only their own appointments are shown

### Requirement: Server enforces employee scoping for staff role on GET /appointments
The `GET /appointments` endpoint SHALL apply a `require_staff_scope` dependency. When the caller's role is `staff`, the dependency SHALL override the `employee_id` query parameter with `current_user.employee_id`, ignoring any client-supplied value. If `current_user.employee_id` is null, the dependency SHALL return HTTP 403. For `admin` and `outlet_admin` roles the dependency is a no-op (passes through unchanged).

#### Scenario: Staff cannot fetch another employee's appointments
- **WHEN** a `staff` user with `employee_id = "e1"` calls `GET /appointments?employee_id=e2`
- **THEN** the response contains only appointments for `"e1"` (the supplied `employee_id` is silently overridden)

#### Scenario: Staff with no employee link receives 403
- **WHEN** a `staff` user with `employee_id = null` calls `GET /appointments`
- **THEN** HTTP 403 is returned

#### Scenario: Admin is unaffected by the dependency
- **WHEN** an `admin` calls `GET /appointments?employee_id=e1`
- **THEN** the response is filtered to `"e1"` as requested (no override applied)

### Requirement: Staff with no linked employee sees an empty state
If a `staff` user has no `employee_id` set on their account, the `/staff/appointments` page SHALL display an informational empty state (the server will have returned HTTP 403, which the frontend catches and renders as a message).

#### Scenario: Unlinked staff sees empty state
- **WHEN** a `staff` user with `employee_id = null` loads `/staff/appointments`
- **THEN** a message is shown: "Your account is not linked to an employee record. Please contact your administrator."
