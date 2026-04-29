## ADDED Requirements

### Requirement: PATCH /appointments/{id} supports partial updates
The system SHALL expose `PATCH /appointments/{appointment_id}` accepting a JSON body with optional fields: `title: str | None`, `description: str | None`, `start_time: datetime | None`, `employee_id: str | None`, `service_id: str | None`, `clear_employee: bool = False`. At least one field (excluding `clear_employee`) must be set. The endpoint SHALL return 200 with the updated `AppointmentOut` on success, 404 if the appointment is not found or not confirmed, and 409 if the update creates a conflict.

#### Scenario: Change service re-computes end_time
- **WHEN** `PATCH /appointments/{id}` is called with `service_id` pointing to a different service
- **THEN** `end_time` is re-computed as `start_time + new_service.duration_minutes`

#### Scenario: Change start_time preserves duration
- **WHEN** `PATCH /appointments/{id}` is called with `start_time` but no `service_id` change
- **THEN** `end_time` is shifted by the same delta as `start_time`

#### Scenario: Clear employee triggers auto-assign
- **WHEN** `PATCH /appointments/{id}` is called with `clear_employee=True`
- **THEN** the system finds an available employee for the service/time and assigns them. If none available, returns 409.

#### Scenario: Self-conflict excluded
- **WHEN** `PATCH /appointments/{id}` is called with a time that overlaps the appointment's current time
- **THEN** the conflict check excludes the appointment being edited and no conflict is raised

#### Scenario: Real conflict returns 409
- **WHEN** `PATCH /appointments/{id}` is called with a time/employee that overlaps another confirmed appointment
- **THEN** the response is HTTP 409 with `ErrorDetail`

#### Scenario: Edit cancelled appointment returns 404
- **WHEN** `PATCH /appointments/{id}` is called for an appointment with status "cancelled"
- **THEN** the response is HTTP 404

#### Scenario: Dry-run edit returns preview
- **WHEN** `PATCH /appointments/{id}?dry_run=true` is called
- **THEN** the response is HTTP 200 with `"dry_run": true` and no changes are persisted

#### Scenario: Customer notification sent on update via WhatsApp
- **WHEN** `PATCH /appointments/{id}` succeeds and the customer has a WhatsApp conversation
- **THEN** the `appointment_updated` WhatsApp template is sent to the customer with variables: customer name, service name, old date/time, new date/time, employee name

#### Scenario: Customer notification sent on update via Messenger/Instagram
- **WHEN** `PATCH /appointments/{id}` succeeds and the customer has a Messenger or Instagram conversation
- **THEN** a free-form text notification is sent to the customer with the updated appointment details

#### Scenario: No notification for web-only customer
- **WHEN** `PATCH /appointments/{id}` succeeds and the customer has no Meta conversation
- **THEN** no notification is sent

#### Scenario: Notification failure does not block update
- **WHEN** the notification send call fails (e.g., outside 24-hour window, template not approved)
- **THEN** the appointment update still succeeds, the error is logged

---

## MODIFIED Requirements

### Requirement: AppointmentService gains update method
`AppointmentService` SHALL expose `update(appointment_id, title=None, description=None, start_time=None, employee_id=None, service_id=None, clear_employee=False, dry_run=False) -> Appointment | ConflictError`. The method SHALL validate the appointment exists and is confirmed, re-compute `end_time` when service or start_time changes, run conflict checking excluding the current appointment, auto-assign an employee when `clear_employee=True`, and reset `reminder_sent=False` when `start_time` changes.

#### Scenario: Update delegates to DAO after validation
- **WHEN** `update(appointment_id, title="New Title")` is called for a confirmed appointment
- **THEN** the appointment is updated in the database with the new title

#### Scenario: Update resets reminder flag on time change
- **WHEN** `update(appointment_id, start_time=new_time)` is called
- **THEN** `reminder_sent` is set to `False`

### Requirement: AppointmentDAO conflict query excludes a given appointment ID
`AppointmentDAO.list_confirmed_in_range()` SHALL accept an optional `exclude_id: str | None = None` parameter. When provided, the appointment with that ID is excluded from the conflict results.

#### Scenario: Self-exclusion works
- **WHEN** `list_confirmed_in_range(start, end, employee_id, exclude_id="apt-1")` is called
- **AND** appointment "apt-1" overlaps the range
- **THEN** "apt-1" is not included in the results
