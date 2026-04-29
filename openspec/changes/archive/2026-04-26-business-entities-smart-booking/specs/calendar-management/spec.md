## MODIFIED Requirements

### Requirement: Appointment data model gains employee, customer, and service references
The `Appointment` domain model SHALL gain three additional optional fields: `employee_id: str | None`, `customer_id: str | None`, and `service_id: str | None`. These are nullable at the database level for migration compatibility but SHALL be populated for all new appointments created via smart booking. The `title` field is retained as a free-form override.

#### Scenario: Appointment created via smart booking has all references set
- **WHEN** an appointment is created via `SmartBookingService.book()`
- **THEN** the appointment has non-null `employee_id`, `customer_id`, and `service_id`

### Requirement: Conflict detection is scoped to the assigned employee
The system SHALL change conflict detection from business-level (all confirmed appointments) to employee-level. When creating an appointment for a specific employee, conflicts are only checked against that employee's existing confirmed appointments.

#### Scenario: Two employees can be booked at the same time
- **WHEN** employee "e1" has a confirmed appointment at 14:00–15:00 and employee "e2" has none
- **THEN** creating an appointment for "e2" at 14:00–15:00 succeeds

#### Scenario: Conflict detected for same employee
- **WHEN** employee "e1" has a confirmed appointment at 14:00–15:00
- **THEN** creating another appointment for "e1" at 14:30–15:30 returns `ConflictError`

### Requirement: Availability checking is scoped to a specific employee
The `check_slots` operation SHALL accept an optional `employee_id` parameter. When provided, it uses that employee's availability rules. If the employee has no rules, global rules (where `employee_id IS NULL`) are used as a fallback. When `employee_id` is not provided, global rules are used (preserving backward compatibility).

#### Scenario: Employee with own rules uses own rules
- **WHEN** employee "e1" has a Monday rule 10:00–16:00 and global Monday rules are 09:00–17:00
- **THEN** `check_slots(date=Monday, employee_id="e1")` returns slots within 10:00–16:00

#### Scenario: Employee without own rules falls back to global
- **WHEN** employee "e2" has no availability rules and global rules are 09:00–17:00
- **THEN** `check_slots(date=Monday, employee_id="e2")` returns slots within 09:00–17:00

#### Scenario: No employee_id uses global rules (backward compat)
- **WHEN** `check_slots(date=Monday)` is called without employee_id
- **THEN** global availability rules are used, preserving existing behaviour
