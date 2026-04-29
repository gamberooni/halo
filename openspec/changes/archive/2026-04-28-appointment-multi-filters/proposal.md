## Why

The Appointments page uses single-select dropdown filters for employees, customers, and services. Staff cannot filter to see appointments for multiple employees (e.g. comparing two stylists' schedules) or multiple services at once. Switching to multi-select checkbox filters with an inline search makes it faster to narrow down exactly which appointments to view.

## What Changes

- Replace the three `<select>` dropdowns (employee, customer, service) with multi-select checkbox filter components
- Each filter includes an inline text search to narrow the checkbox list by name
- A "Select all / Deselect all" toggle checkbox at the top of each filter
- Filter state changes from single `string` to `Set<string>` for each dimension
- Filtering moves from server-side (query params) to client-side (against already-fetched appointments)
- The "Clear filters" button resets all three Sets

## Capabilities

### New Capabilities
- `multi-select-filter`: Reusable multi-select checkbox dropdown component with inline text search and select/deselect all toggle, used for filtering appointments by employee, customer, or service

### Modified Capabilities
- `admin-dashboard`: Appointments view filters change from single-select dropdowns to multi-select checkbox filters with inline search

## Impact

- **Frontend**: `AppointmentsPage.tsx` — new `MultiSelectFilter` component (inline or separate file), Set-based filter state, client-side filtering of appointments
- **No backend changes**: appointment fetching no longer sends filter params; all filtering is client-side
- **No API changes**: no new endpoints
- **No database changes**: no migrations needed
