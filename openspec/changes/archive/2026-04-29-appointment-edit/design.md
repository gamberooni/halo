## Context

The appointments page shows appointments in a calendar and table view. Clicking an appointment opens a detail Sheet with customer info, service, employee, time, and a Cancel button. The backend has `AppointmentService.create()` and `cancel()` but no `update()` method. The DAO already has a generic `update()` that persists field changes. The `Appointment` ORM model already has all the columns needed (`employee_id`, `service_id`, `start_time`, `end_time`, `title`, `description`). No schema changes are required.

The `SmartBookingService.book_any()` already handles auto-assigning an employee for a given service and time — this logic can be reused when the user sets employee to "any available" during an edit.

## Goals / Non-Goals

**Goals:**

- Allow editing service, employee, date/time, and title on a confirmed appointment
- Re-compute `end_time` when the service changes (different duration)
- Run conflict checking against the new time/employee combination
- Support "any available employee" (null employee_id) with auto-assign
- Reset reminder_sent when the appointment time changes
- Pre-populate the edit form with current values
- Show available slots when the user changes service/employee/date
- Notify the customer via their messaging platform when their appointment is updated

**Non-Goals:**

- Editing cancelled appointments (only confirmed appointments are editable)
- Changing the customer on an existing appointment (create a new appointment instead)
- Bulk editing multiple appointments
- Editing appointments created by the agent (same edit flow — no distinction needed)

## Decisions

### 1. PATCH endpoint with partial updates

**Choice**: `PATCH /appointments/{id}` accepts a body with all fields optional. Only provided fields are updated. Unset fields remain unchanged. This lets the frontend send only the changed fields.

```python
class AppointmentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    start_time: datetime | None = None
    employee_id: str | None = None  # None = "any available", not "clear"
    service_id: str | None = None
    clear_employee: bool = False     # explicitly unset employee
```

**Rationale**: Standard REST PATCH semantics. The `clear_employee` flag handles the ambiguity between "employee_id not sent" (don't change) and "employee_id set to None" (change to any available). Without it, there's no way to distinguish "keep current employee" from "switch to any available".

**Alternatives considered**:
- PUT (full replacement) — requires sending all fields every time, fragile
- Separate endpoints per field — over-engineered

### 2. Conflict checking: exclude the current appointment

**Choice**: When checking for conflicts, the `update()` method excludes the appointment being edited from the conflict query. The existing `list_confirmed_in_range` DAO method is extended with an optional `exclude_id` parameter.

**Rationale**: Without exclusion, an appointment editing its own time would always conflict with itself.

### 3. Service change triggers end_time re-computation

**Choice**: When `service_id` changes, `end_time` is re-computed as `start_time + new_service.duration_minutes`. When `start_time` changes without a service change, `end_time` shifts by the same delta (preserving the existing duration). If both change, service duration wins.

```python
if new_service_id:
    new_service = ServiceDAO.get_by_id(new_service_id)
    end_time = start_time + timedelta(minutes=new_service.duration_minutes)
elif new_start_time:
    delta = new_start_time - old_start_time
    end_time = old_end_time + delta
```

**Rationale**: The most intuitive behavior. Changing a 30-minute haircut to a 60-minute massage should adjust the end time to reflect the new duration. Moving the start time should keep the appointment length the same.

### 4. "Any available employee" triggers auto-assign

**Choice**: When `employee_id` is explicitly cleared (`clear_employee=True`), the update method calls `SmartBookingService.book_any()` logic to find an available employee for the new service/time. If no employee is available, returns a `ConflictError`.

**Rationale**: Consistent with the create flow. Staff expect the same "any available" behavior when editing.

### 5. Reminder flag reset on time change

**Choice**: When `start_time` changes, `reminder_sent` is reset to `False` regardless of whether a reminder was already sent. This ensures the reminder scheduler re-evaluates the appointment for the new time window.

**Rationale**: A time change invalidates any previously sent reminder. Resetting is simpler than trying to cancel a sent WhatsApp message.

### 6. Frontend edit form: inline in the detail Sheet

**Choice**: The existing detail Sheet gains an "Edit" button next to "Cancel Appointment". Clicking it transforms the read-only fields into editable inputs (same pattern as the New Appointment form). A "Save" button submits the PATCH. A "Cancel" button returns to read-only mode.

When the service or date changes, the form fetches available employees/slots from `GET /bookings/available` and updates the employee dropdown accordingly.

**Rationale**: Inline editing in the Sheet is less disruptive than opening a second Sheet. The form reuses the same service/employee/date/time inputs from `NewAppointmentForm`.

### 7. Edit only allowed for confirmed appointments

**Choice**: The `update()` method raises `ValueError` if the appointment status is not `CONFIRMED`. The frontend hides the Edit button for cancelled appointments.

**Rationale**: Editing a cancelled appointment would re-activate it implicitly, which is confusing. Staff should create a new appointment instead.

### 8. Customer notification on appointment update

**Choice**: After a successful update, fire-and-forget a notification to the customer via their messaging platform. The notification approach depends on the platform:

- **WhatsApp**: Send an `appointment_updated` template message with variables: customer name, service name, old date/time, new date/time, employee name. This works outside the 24-hour window since it's an approved template.
- **Messenger/Instagram**: Send a free-form text message like "Hi {name}, your appointment for {service} has been updated to {new_time} with {employee}. Please reply if you have questions." This works within the 24-hour messaging window (the customer must have messaged the business within the last 24 hours).
- **WEB (no messaging platform)**: No notification (the customer is actively on the website or will be notified via the next agent interaction).

The notification is triggered from the `PATCH /appointments/{id}` route handler (not the service layer) because it needs access to the conversation/platform info. The route looks up the customer's most recent conversation to determine the platform and `platform_conversation_id`. If no Meta conversation exists for the customer, no notification is sent.

**Rationale**: Customers who booked via WhatsApp/Messenger/Instagram expect to be notified on that same channel when their appointment changes. The notification is fire-and-forget — if it fails (e.g., outside the 24-hour window for Messenger/Instagram, or template not approved for WhatsApp), the update still succeeds and the error is logged.

**Alternatives considered**:
- Notify via all channels (email + WhatsApp + Messenger) — email is not set up, and multi-channel notification is over-engineering
- Only notify via WhatsApp template — ignores Messenger/Instagram customers
- No notification — the customer may miss the change and show up at the wrong time

## Risks / Trade-offs

- **[Race condition on concurrent edits]** → Two staff members editing the same appointment simultaneously. Last-write-wins at the DB level. The conflict check runs on the submitted values, so the final state is consistent. No optimistic locking for now — acceptable for a small team.
- **[Auto-assign may pick a different employee than current]** → When clearing the employee, the auto-assign picks the first available. Staff may not expect this. Mitigated by the edit form showing a confirmation step.
- **[End time re-computation may conflict with next appointment]** → If changing a 30-min to a 60-min service, the new end_time may overlap with the employee's next booking. The conflict check catches this and returns 409.

## Open Questions

- Should the `appointment_updated` notification include a diff of what changed (e.g., "time changed from 2pm to 3pm") or just show the new appointment details? (Current plan: include both old and new date/time in the WhatsApp template variables for clarity.)
