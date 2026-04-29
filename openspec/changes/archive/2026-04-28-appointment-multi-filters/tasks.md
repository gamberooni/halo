## 1. MultiSelectFilter Component

- [x] 1.1 Create `MultiSelectFilter` component in `AppointmentsPage.tsx` (or extract to `frontend/src/components/ui/MultiSelectFilter.tsx`) with props: `label`, `items: {id, name}[]`, `selected: Set<string>`, `onChange: (Set<string>) => void`
- [x] 1.2 Implement trigger button showing label + selected count (e.g. "Employees (2)")
- [x] 1.3 Implement dropdown panel with: search `<Input>`, "Select all" / "Deselect all" toggle checkbox, scrollable checkbox list (max-height ~12rem, overflow-y-auto)
- [x] 1.4 Implement inline text search filtering the checkbox list by `name` using case-insensitive `includes()`
- [x] 1.5 Implement "Select all" / "Deselect all" toggle: label switches based on whether all visible items are checked; toggling selects/deselects all visible items
- [x] 1.6 Implement click-outside-to-close using `useRef` + document click listener
- [x] 1.7 Style dropdown with Tailwind: absolute positioning, white bg, shadow-lg, border, rounded-md, z-50

## 2. Appointments Page Filter State

- [x] 2.1 Replace `filterEmployee: string` with `filterEmployees: Set<string>` (same for customer and service)
- [x] 2.2 Remove `employee_id`, `customer_id`, `service_id` params from the `fetchAppointments` API call — always fetch the full date range
- [x] 2.3 Add client-side filtering: derive `filteredAppts` from `allAppts` using Set.has() checks for each dimension; appointments with null employee/customer/service excluded when that filter is non-empty
- [x] 2.4 Feed `filteredAppts` into calendar events, agenda panel, and table view (replace `allAppts` usage in render)

## 3. Filter Bar UI

- [x] 3.1 Replace the three `<select>` elements (employees, customers, services) with three `<MultiSelectFilter>` instances
- [x] 3.2 Update "Clear filters" button to reset all three Sets (`new Set()`)
- [x] 3.3 Verify the "Show cancelled" toggle still works independently of the multi-select filters

## 4. Verification

- [x] 4.1 Verify selecting multiple employees filters appointments correctly in both calendar and table views
- [x] 4.2 Verify selecting multiple services works and intersects with employee filter
- [x] 4.3 Verify "Select all" / "Deselect all" toggle works correctly
- [x] 4.4 Verify inline search narrows the checkbox list
- [x] 4.5 Verify null-value appointments are hidden when their dimension's filter is active
- [x] 4.6 Verify "Clear filters" resets everything and shows all appointments
- [x] 4.7 Verify click-outside closes the dropdown without losing selection state
