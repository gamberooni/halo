## MODIFIED Requirements

### Requirement: AppointmentService.create accepts employee_id, customer_id, service_id
The `AppointmentService.create()` method SHALL gain three optional parameters: `employee_id: str | None`, `customer_id: str | None`, `service_id: str | None`. When `employee_id` is provided, conflict detection is scoped to that employee's appointments only. When `None`, conflict detection falls back to business-level (all confirmed appointments).

#### Scenario: Create with employee scopes conflict check
- **WHEN** `create(..., employee_id="e1")` is called
- **THEN** only appointments with `employee_id="e1"` are checked for conflicts

### Requirement: AvailabilityService.check_slots accepts optional employee_id
The `AvailabilityService.check_slots(date, employee_id=None)` method SHALL accept an optional `employee_id`. When provided, it queries that employee's rules first; falls back to global rules if none exist.

#### Scenario: check_slots with employee_id uses per-employee rules
- **WHEN** `check_slots(date, employee_id="e1")` is called
- **THEN** "e1"'s availability rules are used for slot computation

### Requirement: BookingDeps gains smart_booking field
The `BookingDeps` dataclass SHALL gain a `smart_booking: SmartBookingService` field. Agent tool functions for smart booking SHALL access it via `ctx.deps.smart_booking`.
