## ADDED Requirements

### Requirement: Employee entity stores personnel profile data
The system SHALL define an `Employee` Pydantic `BaseModel` in `booking_agent.domain.employees.models` with fields: `id: str`, `name: str`, `email: str`, `phone: str | None`, `created_at: datetime`, `updated_at: datetime`. Emails SHALL be unique across all employees. The model SHALL expose a `new(name, email, phone)` classmethod and a `to_orm()` method.

#### Scenario: Create employee
- **WHEN** `Employee.new("Alice", "alice@example.com", "+60123456789")` is called
- **THEN** an `Employee` with a unique id and `CONFIRMED` status is returned

#### Scenario: Duplicate email rejected
- **WHEN** creating an employee with an email that already exists
- **THEN** the DAO raises `ValueError` indicating email is already in use

### Requirement: EmployeeDAO persists employee data
The system SHALL define an `EmployeeDAO(@dataclass, session: AsyncSession)` in `booking_agent.domain.employees.dao` with methods: `create(employee) -> Employee`, `get_by_id(id) -> Employee | None`, `get_by_email(email) -> Employee | None`, `list_all() -> list[Employee]`, `update(employee) -> Employee`, `delete(id) -> bool`.

#### Scenario: Create and retrieve by id
- **WHEN** an employee is created and retrieved by id
- **THEN** all fields match the original

#### Scenario: List all employees
- **WHEN** `list_all()` is called with 3 employees in the DB
- **THEN** all 3 are returned ordered by name

### Requirement: EmployeeService manages employee operations
The system SHALL define an `EmployeeService(@dataclass, session: AsyncSession)` in `booking_agent.domain.employees.service` with methods: `create(name, email, phone) -> Employee`, `get(employee_id) -> Employee`, `list() -> list[Employee]`, `update(employee_id, name, email, phone) -> Employee`, `delete(employee_id) -> bool`. It SHALL raise `ValueError` for not-found operations.

#### Scenario: Create raises on duplicate email
- **WHEN** `create()` is called with an email already used by another employee
- **THEN** `ValueError` is raised

### Requirement: Employees are assigned to services they can deliver
The system SHALL support a many-to-many relationship between employees and services via an `employee_services` junction table. `EmployeeDAO` SHALL expose: `assign_service(employee_id, service_id) -> None`, `unassign_service(employee_id, service_id) -> None`, `list_services(employee_id) -> list[str]` (returns service ids), `list_capable_employees(service_id) -> list[Employee]`.

#### Scenario: Assign and list services
- **WHEN** service "s1" is assigned to employee "e1" and `list_services("e1")` is called
- **THEN** `["s1"]` is returned

#### Scenario: List employees capable of a service
- **WHEN** employees "e1" and "e2" are both assigned to service "s1"
- **THEN** `list_capable_employees("s1")` returns both employees

#### Scenario: Assign already-assigned service is idempotent
- **WHEN** `assign_service("e1", "s1")` is called twice
- **THEN** no error is raised and the assignment exists once
