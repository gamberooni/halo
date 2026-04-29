## MODIFIED Requirements

### Requirement: Appointments view supports manual creation for phone-in bookings
The appointments view SHALL render a FullCalendar monthly/weekly/daily view. Each appointment is shown as a calendar event with title, employee name, and status colour (confirmed = green, cancelled = grey). Clicking an event opens a detail Sheet showing all fields with a cancel action.

Staff SHALL be able to manually create appointments via two entry points:
1. Clicking an empty time slot on the calendar — pre-fills `start_time` in the create form
2. A persistent "New Appointment" button in the page header — opens the form with no pre-fill

The phone-in booking form SHALL include: customer lookup (search by name or email, or create new inline), service selector, employee selector (filtered to employees capable of the selected service), date and time pickers, and an optional notes/title override. On submit, it calls `POST /appointments` (or `SmartBookingService.book()` if service + employee are selected) and refreshes the calendar.

The filter bar SHALL use `MultiSelectFilter` components instead of single-select dropdowns for employees, customers, and services. Filter state SHALL be `Set<string>` per dimension. Filtering SHALL happen client-side against already-fetched appointments — no filter params sent to the API. A "Clear filters" button SHALL reset all three Sets. Appointments with `null` employee/customer/service SHALL be excluded when that dimension's filter has a non-empty selection.

#### Scenario: Phone-in booking — new customer
- **WHEN** a staff member receives a call from a customer not in the system and fills in the form with new customer details, a service, an employee, and a time
- **THEN** the customer is created via `get_or_create`, the appointment is booked, and the event appears on the calendar

#### Scenario: Phone-in booking — returning customer
- **WHEN** a staff member searches by email and selects an existing customer
- **THEN** the existing customer record is used and no duplicate is created

#### Scenario: Conflict detected
- **WHEN** the selected employee already has a confirmed appointment at the chosen time
- **THEN** the form displays a conflict error and does not submit

#### Scenario: Multi-select employee filter
- **WHEN** staff selects 2 employees in the employee filter
- **THEN** only appointments for those 2 employees are shown in the calendar and table

#### Scenario: Combined multi-select filters
- **WHEN** staff selects 2 employees and 1 service
- **THEN** only appointments matching both filters are shown

#### Scenario: Null values excluded when filter active
- **WHEN** staff selects an employee filter and some appointments have no employee assigned
- **THEN** those unassigned appointments are hidden
