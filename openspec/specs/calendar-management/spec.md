## ADDED Requirements

### Requirement: System manages appointment data model
The system SHALL maintain an Appointment data model with the following fields: id (unique), title, description (optional), start_time (datetime with timezone), end_time (datetime with timezone), status (one of: confirmed, cancelled), and created_at.

#### Scenario: Appointment creation with all fields
- **WHEN** a new appointment is created with title "Dentist", start_time "2026-04-28T14:00:00-04:00", end_time "2026-04-28T15:00:00-04:00"
- **THEN** the appointment is stored with status "confirmed", a unique id, and the current timestamp as created_at

### Requirement: System creates appointments with conflict detection
The system SHALL detect time conflicts when creating an appointment. A conflict exists when a new appointment's time range overlaps with any existing confirmed appointment. The system SHALL reject creation if a conflict is found.

#### Scenario: No conflict — appointment created
- **WHEN** creating an appointment for "2026-04-28 14:00–15:00" and no existing appointment overlaps
- **THEN** the appointment is created successfully

#### Scenario: Conflict — appointment rejected
- **WHEN** creating an appointment for "2026-04-28 14:00–15:00" and an existing confirmed appointment covers "2026-04-28 14:30–15:30"
- **THEN** the system rejects the creation and returns the conflicting appointment details

### Requirement: System cancels appointments
The system SHALL allow cancelling a confirmed appointment by id, setting its status to "cancelled". Cancelled appointments SHALL NOT conflict with new appointments.

#### Scenario: Cancel existing appointment
- **WHEN** cancelling a confirmed appointment by id
- **THEN** the appointment status changes to "cancelled" and the time slot becomes available

#### Scenario: Cancel already cancelled appointment
- **WHEN** attempting to cancel an appointment that is already cancelled
- **THEN** the system returns an error indicating the appointment is already cancelled

### Requirement: System lists appointments for a given date range
The system SHALL return a list of appointments (both confirmed and cancelled) within a specified date range, ordered by start_time.

#### Scenario: List appointments for a week
- **WHEN** querying appointments from "2026-04-27" to "2026-04-30"
- **THEN** the system returns all appointments whose start_time falls within that range, ordered by start_time ascending

### Requirement: System checks available time slots
Given a date and a set of availability rules, the system SHALL return a list of free time slots that do not overlap with any confirmed appointments.

#### Scenario: Check availability for a day with existing bookings
- **WHEN** checking availability for "2026-04-28" with working hours 09:00–17:00, and there is a confirmed appointment from 14:00–15:00
- **THEN** the system returns available slots: 09:00–14:00 and 15:00–17:00

### Requirement: System manages availability rules
The system SHALL support defining recurring availability rules with a day_of_week, start_time, and end_time. These rules define the default windows when bookings are allowed.

#### Scenario: Add a working hours rule
- **WHEN** adding a rule: Monday, 09:00–17:00
- **THEN** the system stores the rule and uses it when checking availability for Mondays

#### Scenario: Multiple rules for same day
- **WHEN** adding rules for Monday: 09:00–12:00 and 13:00–17:00
- **THEN** availability checks for Monday reflect both windows (with a lunch gap)

### Requirement: Mutation operations respect dry run flag
Tool functions that mutate state (create_appointment, cancel_appointment) SHALL check `ctx.deps.dry_run`. When `True`, they SHALL return a preview description of the intended action without persisting changes. The preview SHALL include all details the user would see after a real operation (appointment title, times, status). The response SHALL be prefixed with "DRY RUN — no changes were made".

#### Scenario: Create appointment in dry run mode
- **WHEN** `dry_run` is True and the create_appointment tool is called with title "Team standup", start "2026-04-28T10:00", end "2026-04-28T10:30"
- **THEN** the tool returns a preview: "DRY RUN — no changes were made. Would create appointment: 'Team standup' on 2026-04-28 from 10:00 to 10:30 (confirmed)" without writing to the database

#### Scenario: Cancel appointment in dry run mode
- **WHEN** `dry_run` is True and the cancel_appointment tool is called for appointment "abc-123"
- **THEN** the tool returns a preview: "DRY RUN — no changes were made. Would cancel appointment: 'Dentist' on 2026-04-28 from 14:00 to 15:00" without changing the database

#### Scenario: Read-only operations unaffected by dry run
- **WHEN** `dry_run` is True and the check_availability or list_appointments tools are called
- **THEN** the tools execute normally, returning real data from the database

---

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
