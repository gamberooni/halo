## MODIFIED Requirements

### Requirement: Employee entity stores personnel profile data
The system SHALL define an `Employee` Pydantic `BaseModel` in `booking_agent.domain.employees.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `is_active: bool`, `linked: bool`, `outlet_ids: list[str]`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all employees. The model SHALL expose a `new(name, email, phone)` classmethod and a `to_orm()` method. The `outlet_ids` field SHALL be populated at query time from the `employee_outlets` junction table (not a DB column on employees).

#### Scenario: Create employee
- **WHEN** `Employee.new("Alice", "alice@example.com", "+60123456789")` is called
- **THEN** an `Employee` with a unique id is returned with `outlet_ids = []`

#### Scenario: Duplicate email rejected
- **WHEN** creating an employee with an email that already exists
- **THEN** the DAO raises `ValueError` indicating email is already in use

#### Scenario: Employee with outlet assignments returns outlet_ids
- **WHEN** employee `"e1"` is assigned to outlets `"o1"` and `"o2"` and `get_by_id("e1")` is called
- **THEN** the returned `Employee` has `outlet_ids = ["o1", "o2"]`

## ADDED Requirements

### Requirement: EmployeeDAO includes outlet assignment methods
The `EmployeeDAO` SHALL expose `list_outlets(employee_id: str) -> list[str]` (returns outlet_id strings from `employee_outlets`), `assign_outlet(employee_id, outlet_id) -> None`, and `unassign_outlet(employee_id, outlet_id) -> None`. All `EmployeeDAO` fetch methods (`get_by_id`, `get_by_email`, `list_all`) SHALL populate `outlet_ids` on the returned `Employee` objects.

#### Scenario: Assign and list outlets
- **WHEN** outlet `"o1"` is assigned to employee `"e1"` and `list_outlets("e1")` is called
- **THEN** `["o1"]` is returned

#### Scenario: list_all populates outlet_ids
- **WHEN** `list_all()` is called and employee `"e1"` is in outlet `"o1"`
- **THEN** the returned employee has `outlet_ids = ["o1"]`

#### Scenario: Assign already-assigned outlet is idempotent
- **WHEN** `assign_outlet("e1", "o1")` is called twice
- **THEN** no error is raised and the assignment exists once

### Requirement: EmployeeOut includes outlet_ids
The `EmployeeOut` API DTO SHALL include `outlet_ids: list[str] = []`. The employees API endpoints SHALL populate this field for all responses.

#### Scenario: GET /employees returns outlet_ids per employee
- **WHEN** `GET /employees` is called and employee `"e1"` is assigned to `"o1"`
- **THEN** the response for `"e1"` includes `outlet_ids: ["o1"]`

### Requirement: Employees table shows Outlets column
The `EmployeesPage` table SHALL include an "Outlets" column showing a badge for each outlet the employee is assigned to, using the outlet name. The column SHALL be hidden when the page is rendered in the outlet view context (where outlet scope is implicit).

#### Scenario: Outlets column shows badge per assigned outlet
- **WHEN** employee `"e1"` is assigned to outlets `"o1"` (name: "Branch A") and `"o2"` (name: "Branch B")
- **THEN** the table row shows two badges: "Branch A" and "Branch B"

#### Scenario: Outlets column hidden in outlet view
- **WHEN** `EmployeesPage` is rendered inside the `/outlet/*` view
- **THEN** the Outlets column is not present in the table

### Requirement: Employee edit sheet includes outlet assignment checkboxes
The employee edit Sheet SHALL include an "Outlet Assignments" section with a checkbox list of all outlets. Checking or unchecking an outlet SHALL call `assign_outlet` or `unassign_outlet` on save.

#### Scenario: Edit sheet shows checked outlets
- **WHEN** the edit sheet opens for employee `"e1"` assigned to `"o1"`
- **THEN** the `"o1"` checkbox is pre-checked and all other outlet checkboxes are unchecked
