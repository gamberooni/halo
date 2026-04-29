## Why

The appointments page currently only supports creating and cancelling appointments. Staff cannot edit an existing appointment — if a customer wants to change their service, time, or employee, the staff member must cancel and re-create. This is error-prone (forgetting to re-create), loses the appointment history trail, and sends unnecessary cancellation notifications. A proper edit flow lets staff modify an appointment in place with conflict checking.

## What Changes

- Add `PATCH /appointments/{id}` endpoint that accepts optional fields: `service_id`, `start_time`, `employee_id`, `title`, `description`
- Add `AppointmentService.update()` method with conflict checking against the new time/employee
- Add `AppointmentUpdate` request model and update `AppointmentOut` response
- Add an edit form in the frontend appointments detail Sheet with service, employee, date/time, and title fields
- Pre-populate the edit form with current appointment values
- Re-use the existing `GET /bookings/available` endpoint to show available slots when changing service/employee/date
- Support changing the employee to "any available" (null employee_id), re-running the auto-assign logic
- Re-compute `end_time` when `service_id` changes (new service's `duration_minutes`)
- Reset `reminder_sent = False` when appointment time changes (so the reminder scheduler re-sends)
- Send a notification to the customer via their messaging platform (WhatsApp/Messenger/Instagram) when an appointment is edited — using a WhatsApp template (`appointment_updated`) for WhatsApp, and free-form text for Messenger/Instagram within the 24-hour window

## Capabilities

### Modified Capabilities

- `http-api`: Add `PATCH /appointments/{id}` endpoint accepting partial updates for service_id, start_time, employee_id, title, description. Returns updated `AppointmentOut` or 409 on conflict.
- `booking-service`: Add `AppointmentService.update()` method with conflict checking, service duration re-computation, reminder_sent reset, and customer notification trigger.
- `data-persistence`: `AppointmentDAO` gains `update()` method support for the new fields.
- `admin-dashboard`: Appointments detail Sheet gains an Edit mode with form fields for service, employee, date, time, and title.
- `meta-webhook`: Add `appointment_updated` WhatsApp template. Fire-and-forget notification on appointment update via the customer's messaging platform.

## Impact

- **Backend API**: New `PATCH /appointments/{id}` endpoint in `src/booking_agent/api/routes/appointments.py`
- **Backend service**: New `update()` method in `src/booking_agent/domain/appointments/service.py`
- **Backend DAO**: Existing `update()` in `src/booking_agent/domain/appointments/dao.py` supports field updates
- **Backend models**: New `AppointmentUpdate` in `src/booking_agent/api/models/appointments.py`
- **Backend notifications**: Fire-and-forget notification to customer's platform on update (WhatsApp template or Messenger/Instagram text)
- **Frontend**: `AppointmentsPage.tsx` gains edit mode in the detail Sheet
- **No database migration**: All columns already exist on `appointments` table
