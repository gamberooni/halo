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

### Requirement: Staff with no linked employee sees an empty state
If a `staff` user has no `employee_id` set on their account, the page SHALL display an informational empty state explaining that their account is not linked to an employee record and they should contact an admin.

#### Scenario: Unlinked staff sees empty state
- **WHEN** a `staff` user with `employee_id = null` loads `/staff/appointments`
- **THEN** a message is shown: "Your account is not linked to an employee record. Please contact your administrator."
