## ADDED Requirements

### Requirement: Smart booking finds eligible employees with available time slots for a service on a given date
The system SHALL define a `SmartBookingService(@dataclass, session: AsyncSession)` in `booking_agent.domain.smart_booking.service`. It SHALL expose a method `find_available_employees(service_id: str, date: datetime) -> list[EmployeeAvailability]` where `EmployeeAvailability` is a Pydantic model with fields `employee: Employee` and `slots: list[TimeSlot]`.

The method SHALL:
1. Look up the service by id — raise `ValueError` if not found
2. Find all employees assigned to that service via `employee_services`
3. For each employee, compute their free time slots on the given date using per-employee availability rules (falling back to global rules if none exist)
4. Exclude employees with no free slots
5. Return the list ordered by employee name

#### Scenario: Service with two eligible employees
- **WHEN** service "s1" is assigned to employees "e1" and "e2", both have availability rules for the requested date, and neither has conflicting confirmed appointments
- **THEN** `find_available_employees("s1", date)` returns both employees with their respective free slots

#### Scenario: Employee with no availability returns no slots
- **WHEN** employee "e1" has no availability rules for the requested day and no global rules exist
- **THEN** "e1" is excluded from the results

#### Scenario: Employee with conflicting appointment has reduced slots
- **WHEN** employee "e1" has a confirmed appointment from 14:00–15:00 and global hours are 09:00–17:00
- **THEN** "e1"'s slots are [09:00–14:00, 15:00–17:00]

#### Scenario: Unknown service raises ValueError
- **WHEN** `find_available_employees("nonexistent", date)` is called
- **THEN** `ValueError` is raised

### Requirement: Smart booking creates an appointment for a specific employee, customer, and service
The system SHALL expose a method `book(service_id, employee_id, customer_email, customer_name, customer_phone, start_time, dry_run) -> Appointment | ConflictError` on `SmartBookingService`.

The method SHALL:
1. Look up the service — raise `ValueError` if not found
2. Look up the employee — raise `ValueError` if not found
3. Verify the employee is assigned to the service — raise `ValueError` if not
4. Compute `end_time = start_time + service.duration_minutes`
5. Get or create the customer by email
6. Check for conflicts on the employee's appointments only
7. If `dry_run=True`, return preview without persisting
8. Otherwise, create and persist the appointment with references to employee, customer, and service

#### Scenario: Successful booking
- **WHEN** `book("s1", "e1", "bob@example.com", "Bob", None, start_time, dry_run=False)` is called and there are no conflicts for e1
- **THEN** an `Appointment` is created with employee_id="e1", customer_id set to Bob's id, service_id="s1", and end_time computed from the service duration

#### Scenario: Conflict on employee raises ConflictError
- **WHEN** employee "e1" already has a confirmed appointment overlapping the requested time
- **THEN** `ConflictError` is returned (not raised)

#### Scenario: Employee not assigned to service raises ValueError
- **WHEN** `book("s1", "e2", ...)` is called but "e2" is not assigned to "s1"
- **THEN** `ValueError` is raised

### Requirement: EmployeeAvailability is a domain value object
The system SHALL define `EmployeeAvailability(BaseModel)` in `booking_agent.domain.smart_booking.models` with fields: `employee: Employee` and `slots: list[TimeSlot]`.
