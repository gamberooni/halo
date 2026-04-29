## MODIFIED Requirements

### Requirement: EmployeeOut response includes linked indicator
`EmployeeOut` (the API response model for employee endpoints) SHALL include a `linked: bool` field. `linked` is `True` when an active `User` record exists in the `users` table with `employee_id` equal to this employee's `id`; `False` otherwise. The field SHALL be computed at query time via a LEFT JOIN or correlated subquery — it SHALL NOT be stored as a column on the `employees` table.

`EmployeeDAO.list_all()` and `EmployeeDAO.get_by_id()` SHALL be updated to return `linked` alongside each employee record. `EmployeeService` SHALL propagate `linked` through to the response model.

#### Scenario: Employee with linked user account
- **WHEN** `GET /employees` is called and employee "e1" has a `User` record with `employee_id = "e1"`
- **THEN** the response includes `"linked": true` for that employee

#### Scenario: Employee without linked user account
- **WHEN** `GET /employees` is called and employee "e2" has no `User` record referencing it
- **THEN** the response includes `"linked": false` for that employee

#### Scenario: Deactivated user does not count as linked
- **WHEN** `GET /employees` is called and the only `User` referencing employee "e3" has `is_active = False`
- **THEN** the response includes `"linked": false` for that employee

#### Scenario: Single employee GET includes linked field
- **WHEN** `GET /employees/{id}` is called for an employee with a linked active user
- **THEN** the response includes `"linked": true`
