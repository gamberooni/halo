## 1. Backend: Domain Model and DAO

- [x] 1.1 Add `exclude_id: str | None = None` parameter to `AppointmentDAO.list_confirmed_in_range()` — exclude the given appointment ID from the conflict query
- [x] 1.2 Verify `AppointmentDAO.update()` handles updating `employee_id`, `service_id`, `start_time`, `end_time`, `title`, `description`, `reminder_sent` fields

## 2. Backend: AppointmentService.update()

- [x] 2.1 Add `update()` method to `AppointmentService` accepting: `appointment_id`, `title`, `description`, `start_time`, `employee_id`, `service_id`, `clear_employee`, `dry_run`
- [x] 2.2 Validate appointment exists and status is CONFIRMED — raise ValueError otherwise
- [x] 2.3 If `service_id` changes: look up new service, re-compute `end_time = start_time + new_service.duration_minutes`
- [x] 2.4 If `start_time` changes without service change: shift `end_time` by same delta
- [x] 2.5 If `clear_employee=True`: call auto-assign logic (find available employee for service/time), raise ConflictError if none available
- [x] 2.6 If `employee_id` is provided and changed: validate employee exists and is assigned to the service
- [x] 2.7 Run conflict check with `exclude_id=appointment_id` against new time/employee combination — return ConflictError if overlap found
- [x] 2.8 If `start_time` changed: set `reminder_sent = False`
- [x] 2.9 Build updated `Appointment` domain object, persist via `dao.update()` (or return preview if `dry_run=True`)

## 3. Backend: API Models

- [x] 3.1 Create `AppointmentUpdate(BaseModel)` in `src/booking_agent/api/models/appointments.py` with optional fields: `title`, `description`, `start_time`, `employee_id`, `service_id`, `clear_employee: bool = False`
- [x] 3.2 Add validation: at least one field must be set (excluding `clear_employee`)

## 4. Backend: API Route

- [x] 4.1 Add `PATCH /appointments/{appointment_id}` to `src/booking_agent/api/routes/appointments.py`
- [x] 4.2 Accept `AppointmentUpdate` body, call `AppointmentService.update()`
- [x] 4.3 Return 200 with updated `AppointmentOut` (enriched with names) on success
- [x] 4.4 Return 409 with `ErrorDetail` on conflict
- [x] 4.5 Return 404 on `ValueError` (appointment not found or not confirmed)
- [x] 4.6 Support `?dry_run=true` query parameter (return preview, no persist)
- [x] 4.7 After successful update: fire-and-forget customer notification — look up customer's most recent conversation to determine platform, send WhatsApp template or Messenger/Instagram text message with updated appointment details

## 5. Frontend: Edit Form in Detail Sheet

- [x] 5.1 Add `isEditing` state to `AppointmentsPage.tsx`
- [x] 5.2 Add "Edit" button in the detail Sheet (visible only when `status === "confirmed"` and `!isEditing`)
- [x] 5.3 When Edit is clicked: populate form state from `selectedAppt`, set `isEditing = true`
- [x] 5.4 Render edit form fields in the Sheet: service (select), employee (select with "Any available"), date, time, title
- [x] 5.5 When service or date changes: fetch available employees/slots from `GET /bookings/available?service_id=&date=`
- [x] 5.6 Filter employee dropdown to only show employees returned by the available endpoint
- [x] 5.7 Compute new `end_time` when service changes (use service's `duration_minutes`)
- [x] 5.8 On Save: call `PATCH /appointments/:id` with changed fields only
- [x] 5.9 Handle 409 conflict: show error message with conflict detail
- [x] 5.10 On success: close edit mode, refresh appointments list, update `selectedAppt`
- [x] 5.11 On Cancel: reset form state, set `isEditing = false`
- [x] 5.12 Hide the "Cancel Appointment" button when in edit mode

## 6. Verification

- [ ] 6.1 Verify `PATCH /appointments/{id}` with `service_id` change re-computes `end_time` from new service duration
- [ ] 6.2 Verify `PATCH /appointments/{id}` with `start_time` change shifts `end_time` by same delta
- [ ] 6.3 Verify conflict check excludes the appointment being edited (no self-conflict)
- [ ] 6.4 Verify conflict check returns 409 when the new time/employee overlaps another appointment
- [ ] 6.5 Verify `clear_employee=True` triggers auto-assign and returns the assigned employee
- [ ] 6.6 Verify `reminder_sent` is reset to `false` when `start_time` changes
- [ ] 6.7 Verify editing a cancelled appointment returns 404
- [ ] 6.8 Verify dry-run mode returns preview without persisting
- [ ] 6.9 Verify edit form pre-populates with current values
- [ ] 6.10 Verify employee dropdown updates when service changes
- [ ] 6.11 Verify save calls `PATCH /appointments/:id` and refreshes the list
- [ ] 6.12 Verify customer receives WhatsApp template notification when appointment is updated and customer has a WhatsApp conversation
- [ ] 6.13 Verify customer receives Messenger/Instagram text notification when appointment is updated and customer has a Messenger/Instagram conversation
- [ ] 6.14 Verify no notification is sent when customer has no Meta conversation (web-only customer)
- [ ] 6.15 Verify notification failure does not block the update (fire-and-forget)
