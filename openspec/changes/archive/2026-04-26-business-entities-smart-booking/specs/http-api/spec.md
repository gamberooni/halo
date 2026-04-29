## MODIFIED Requirements

### Requirement: Employee CRUD endpoints
The system SHALL expose REST endpoints under `/employees`:
- `GET /employees` — list all employees with their assigned services
- `POST /employees` — create an employee; returns 201
- `GET /employees/{id}` — get employee by id; 404 if not found
- `PATCH /employees/{id}` — update name/email/phone; 404 if not found
- `DELETE /employees/{id}` — delete employee; 204 on success, 404 if not found
- `POST /employees/{id}/services/{service_id}` — assign service to employee; 204
- `DELETE /employees/{id}/services/{service_id}` — unassign service; 204

#### Scenario: Create employee returns 201
- **WHEN** `POST /employees` is called with valid name and email
- **THEN** HTTP 201 with employee JSON is returned

#### Scenario: Assign non-existent service returns 404
- **WHEN** `POST /employees/{id}/services/nonexistent` is called
- **THEN** HTTP 404 is returned

### Requirement: Customer CRUD endpoints
The system SHALL expose REST endpoints under `/customers`:
- `GET /customers` — list all customers
- `POST /customers` — create a customer; 201 on success, 409 if email already exists
- `GET /customers/{id}` — get by id; 404 if not found
- `PATCH /customers/{id}` — update; 404 if not found
- `DELETE /customers/{id}` — delete; 204 on success

### Requirement: Service catalog endpoints
The system SHALL expose REST endpoints under `/services`:
- `GET /services` — list all services
- `POST /services` — create a service; returns 201
- `GET /services/{id}` — get by id; 404 if not found
- `PATCH /services/{id}` — update; 404 if not found
- `DELETE /services/{id}` — delete; 204 on success

### Requirement: Smart booking endpoint
The system SHALL expose `GET /bookings/available` with query parameters `service_id` and `date` (ISO 8601). It SHALL return a list of `EmployeeAvailabilityOut` objects, each with `employee` and `slots` fields.

#### Scenario: Returns eligible employees with slots
- **WHEN** `GET /bookings/available?service_id=s1&date=2026-04-28` is called
- **THEN** HTTP 200 with list of employees who can deliver the service and their free slots on that date

#### Scenario: Unknown service returns 404
- **WHEN** `GET /bookings/available?service_id=nonexistent&date=2026-04-28` is called
- **THEN** HTTP 404

### Requirement: POST /appointments gains optional employee, customer, service fields
The existing `POST /appointments` endpoint SHALL accept optional `employee_id`, `customer_id`, and `service_id` fields. When `employee_id` is present, conflict checking is employee-scoped.

### Requirement: GET /appointments response includes employee, customer, service references
`AppointmentOut` SHALL include `employee_id`, `customer_id`, and `service_id` fields (nullable strings).
