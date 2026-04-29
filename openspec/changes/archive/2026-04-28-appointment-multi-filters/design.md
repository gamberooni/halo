## Context

The Appointments page (`AppointmentsPage.tsx`) currently uses three HTML `<select>` dropdowns for filtering by employee, customer, and service. Each filter accepts a single value. The filter values are sent as query params to `GET /appointments`. The page already fetches appointments for a ~3-month window and renders them in both calendar and table views.

## Goals / Non-Goals

**Goals:**
- Replace single-select dropdowns with multi-select checkbox filters
- Add inline text search inside each filter dropdown
- Add "Select all / Deselect all" toggle
- Move filtering to client-side (remove server-side filter params)
- Reusable `MultiSelectFilter` component

**Non-Goals:**
- Server-side multi-value filtering (overkill for a 3-month window)
- Persisting filter selections across page navigations
- Filtering on other pages

## Decisions

### 1. Client-side only filtering

**Choice**: Stop sending `employee_id`, `customer_id`, `service_id` to `GET /appointments`. Always fetch the full date range. Filter in the browser using `Set<string>` intersection.

**Alternatives considered**:
- Server-side `IN()` filtering — requires DAO/service/API changes for minimal benefit (3 months of appointments is typically <500 rows)

**Rationale**: The page already fetches a wide date range. Adding server-side multi-ID support would touch 4 backend files for no meaningful performance gain.

### 2. Filter state: `Set<string>` per dimension

**Choice**:
```
filterEmployee: string → filterEmployees: Set<string>
filterCustomer: string → filterCustomers: Set<string>
filterService: string  → filterServices: Set<string>
```

**Rationale**: Sets provide O(1) `.has()` lookups for filtering and natural `.add()`/`.delete()` semantics for checkbox toggling.

### 3. MultiSelectFilter as inline component in AppointmentsPage

**Choice**: Define `MultiSelectFilter` as a function component in the same file (or extracted to `components/ui/` if reused later).

**Component props**:
```tsx
interface MultiSelectFilterProps {
  label: string;           // e.g. "Employees"
  items: { id: string; name: string }[];
  selected: Set<string>;
  onChange: (next: Set<string>) => void;
}
```

**Alternatives considered**:
- External npm dropdown component (e.g. react-select) — adds dependency, hard to style consistently with existing UI
- Building a full popover library — overkill

**Rationale**: A lightweight inline component using relative positioning and `useRef` + click-outside detection keeps it simple and consistent with existing Tailwind styling.

### 4. Dropdown structure

**Choice**:
- Trigger button: shows label + count (e.g. "Employees (2)")
- Dropdown panel: search input → "Select all" / "Deselect all" toggle → scrollable checkbox list
- Click outside closes dropdown
- Toggle label changes based on whether all visible items are checked

### 5. Null values excluded when filter active

**Choice**: Appointments with `null` employee/customer/service are hidden when that dimension's filter has a non-empty selection.

**Rationale**: If staff is filtering to see "Alice and Bob's appointments", unassigned appointments would be noise. When the filter is empty, null-value appointments show normally.

## Risks / Trade-offs

- **[Client-side memory for large clinics]** → A 3-month window with 1000+ appointments is still trivial for JS Set operations. Acceptable.
- **[Dropdown positioning on small screens]** → The dropdown uses absolute positioning. On narrow viewports it may overflow. Mitigated by `max-w-xs` constraint and the filter bar being a `flex-wrap` container.
- **[No debounce needed]** → The search inside the dropdown filters a short list (employees ~10-50 items). `includes()` on each keystroke is instant.
