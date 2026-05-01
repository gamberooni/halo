## Context

The application currently exposes a single flat admin SPA where every authenticated user — regardless of whether they are a global admin, an outlet manager, or a front-desk staff member — sees every piece of data across all outlets. The backend has two roles (`admin`, `staff`) and no concept of outlet-scoped access. The `role` column is a plain `VARCHAR` with an application-level enum, so adding a third role requires only a code change. The frontend has no route-level role enforcement; the only guard is a `RequireRole` render wrapper used exclusively on the orphaned `UsersPage`.

This change introduces three-tier role-based access, two DB migrations, three new backend API surface areas, and a full restructure of the frontend routing tree. All existing functionality is preserved; scope is narrowed or elevated depending on the viewer's role.

## Goals / Non-Goals

**Goals:**
- Three roles: `admin` (global), `outlet_admin` (scoped to one or more outlets via employee link), `staff` (scoped to own appointments)
- Single SPA with three route prefixes — `/admin/*`, `/outlet/*`, `/staff/*` — each enforced by role guards
- Outlet context propagation: a `selectedOutletId` in React context drives all API filter params for outlet-scoped pages; a sidebar switcher changes it for multi-outlet users
- Global admin can navigate into any outlet's view and return to `/admin` with a single button
- `business_closures` upgraded to date ranges; dedicated `/admin/closures` page
- Per-outlet service activation via a new `outlet_services` overlay table
- `EmployeeOut` and `UserBasicOut` surface `outlet_ids` so the frontend never makes a second request for outlet scope
- Multi-day leave/closure calendar events rendered as single spanning FullCalendar banners
- `UsersPage` and `ChangePasswordPage` wired into the router

**Non-Goals:**
- Per-outlet appointment booking rules (pricing, slot durations) — services remain globally defined
- Push notifications or real-time SSE changes scoped by outlet
- Row-level security enforced at the database layer — enforcement is at the API/service layer only
- Mobile / responsive layout changes beyond what the existing Tailwind classes provide
- Migrating existing raw-axios data fetching to TanStack Query (installed but unused — left for a separate change)

## Decisions

### D1 — `outlet_admin` scoped via `employee_id → employee_outlets`, not a new junction table

**Decision:** An `outlet_admin`'s outlet scope is derived from their linked `employee_id` and the existing `employee_outlets` join table. No `user_outlets` table is added.

**Rationale:** The requirement states outlet admins are always linked to an employee. Deriving scope from the employee link avoids a second source of truth. `employee_outlets` already exists and is maintained by the employees management UI.

**Alternative considered:** A dedicated `user_outlets` table (independent of employee linkage). Rejected because it would allow an outlet admin to be assigned to outlets inconsistent with their employee record, creating drift.

**Consequence:** The `UsersPage` create/edit form must enforce that `role = outlet_admin` requires a linked employee, and the employee must already be assigned to at least one outlet. The UI should surface a warning if the selected employee has no outlet assignments.

---

### D2 — `outlet_ids` denormalised into `UserBasicOut` at login, re-hydrated via `GET /auth/me`

**Decision:** The login response (`UserBasicOut`) includes `outlet_ids: list[str]` populated from `employee_outlets`. A new `GET /auth/me` endpoint re-populates this on page refresh, replacing the current reliance on `localStorage` alone.

**Rationale:** Outlet IDs are needed immediately after login to determine the redirect route and to initialise the outlet context. Fetching them lazily (a second API call post-login) would cause a flash or redirect delay. Storing them in `localStorage` works but goes stale if outlet assignments change; `GET /auth/me` gives a fresh copy on each page load.

**Alternative considered:** Store outlet IDs only in the JWT payload. Rejected because JWTs have a 15-minute expiry and the payload would be stale if an admin reassigns outlets between token refreshes.

---

### D3 — Outlet context lives in a dedicated `OutletContext`, separate from `AuthContext`

**Decision:** A new `OutletContext` (`src/lib/outletContext.tsx`) holds `selectedOutletId` and `setSelectedOutletId`. It is initialised from `auth.outlet_ids[0]` on mount. `AuthContext` does not store the selected outlet.

**Rationale:** Auth state (token, user, role) has a different lifecycle from the selected outlet (session-level UI state that changes via the switcher). Mixing them into one context would cause the entire auth-dependent tree to re-render on every outlet switch.

**Implementation:** `OutletProvider` wraps only the `/outlet/*` layout subtree. The `/admin/*` and `/staff/*` subtrees do not mount an `OutletProvider` — they never need `selectedOutletId`.

---

### D4 — Page components accept an `outletId` prop; no full forking

**Decision:** Existing page components (`AppointmentsPage`, `EmployeesPage`, `CustomersPage`, `AvailabilityPage`, `LiveQueuePage`) are extended with an optional `outletId?: string` prop. When provided, it is forwarded as a query param to all API calls. The `/outlet/*` routes pass `selectedOutletId` from `OutletContext`; the `/admin/*` routes pass nothing (no filter).

**Rationale:** Forking pages doubles maintenance burden. Prop-driven filtering keeps logic in one place. The existing multi-select employee/customer/service filters already demonstrate this pattern (query params on re-fetch).

**Outlet-specific differences managed via additional boolean props:**
- `EmployeesPage`: `hideOutletColumn?: boolean` (true in outlet view), `hideOutletAssignment?: boolean` (true in outlet view — outlet admins cannot change outlet assignments)
- `AppointmentsPage`: employee selector in "New Appointment" sheet is pre-filtered to outlet employees when `outletId` is set

---

### D5 — `OutletServicesPage` is a new standalone component, not a fork of `ServicesPage`

**Decision:** The outlet services page is a new component (`src/pages/outlet/services/OutletServicesPage.tsx`) that calls `GET /outlets/{outlet_id}/services` rather than reusing `ServicesPage`.

**Rationale:** The outlet services view has fundamentally different behaviour from the global services page: no create/edit/deactivate affordances, different data source (`outlet_is_active` overlay), toggle-switch UX instead of a modal form. Sharing the component would require more conditional branches than the component is worth.

---

### D6 — `outlet_services` as an overlay table with absence-means-active semantics

**Decision:** A missing `outlet_services` row means the service is active at that outlet. Only rows where `is_active = false` need to be stored to suppress a service.

**Rationale:** There are currently ~O(10) services and ~O(10) outlets. Pre-populating every (outlet, service) pair on outlet creation is unnecessary churn. The API query for `GET /outlets/{id}/services` performs a LEFT JOIN: `SELECT s.*, COALESCE(os.is_active, true) AS outlet_is_active FROM services s LEFT JOIN outlet_services os ON os.outlet_id = :id AND os.service_id = s.id WHERE s.is_active = true`.

---

### D7 — Closure migration: add columns, migrate data, drop old column — single Alembic revision

**Decision:** The `business_closures` migration adds `from_date` and `to_date` with temporary defaults, back-fills from `date`, then drops `date` and the unique constraint — all in one revision with both `upgrade()` and `downgrade()` implemented.

**Rationale:** Two-revision approaches (add columns, then drop old column) add complexity for a table that has no FK references to `date`. A single atomic revision is safer and simpler.

**Downgrade strategy:** `downgrade()` adds `date` back, populates it from `from_date`, then drops `from_date` and `to_date`. Rows where `from_date != to_date` lose the range (collapsed to `from_date`) — acceptable since the production table will be empty or small at the time of deployment.

---

### D8 — Calendar block merging done entirely on the frontend; API unchanged

**Decision:** The `/availability/calendar` API continues to return one block per date. The `ScheduleCalendar` component runs a merge pass before constructing FullCalendar events.

**Rationale:** The API contract is already consumed by other potential clients. Changing it to return ranges would be a breaking change to `CalendarBlockOut`. The merge is pure frontend logic (sort by date, scan for consecutive runs) — O(n log n) over at most 42×N blocks (42-day max window × employees).

**Merge key:** `${employee_id}::${type}::${leave_id ?? closure_id ?? notes ?? ""}`. Consecutive dates within the same key are merged. Working-hour blocks (`type = "schedule"` or `"rule"`, `is_day_off = false`) are explicitly excluded from merging — each day's working window is independent.

---

### D9 — Single SPA, three route-prefix trees, one shared `AdminLayout` shell

**Decision:** All three views (`/admin/*`, `/outlet/*`, `/staff/*`) use the same `AdminLayout` shell component. The shell renders different nav items, an optional outlet switcher, and an optional "Return to Admin Dashboard" button depending on `user.role` and `location.pathname`.

**Rationale:** A separate SPA (like the existing `chat.html`) would require duplicating the auth interceptor, SSE connection, and layout shell. One shell with conditional rendering is simpler and keeps the bundle unified.

**Route tree structure:**
```
/admin/login                    → LoginPage (public)
/admin/*                        → ProtectedRoute(allowedRoles=["admin"]) → AdminLayout → outlet
/outlet/select                  → ProtectedRoute(allowedRoles=["admin","outlet_admin"]) → OutletSelectPage
/outlet/*                       → ProtectedRoute(allowedRoles=["admin","outlet_admin"]) → OutletProvider → AdminLayout → outlet
/staff/*                        → ProtectedRoute(allowedRoles=["admin","outlet_admin","staff"]) → AdminLayout → outlet
```

`ProtectedRoute` redirects unauthorised roles to their own home route, not to the login page.

---

### D10 — Backend: dedicated outlet-scoped routes under `/outlets/{outlet_id}/`

**Decision:** Outlet-scoped list operations are exposed as dedicated routes nested under the existing `/outlets` router:

```
GET /outlets/{outlet_id}/appointments
GET /outlets/{outlet_id}/employees
GET /outlets/{outlet_id}/customers
GET /outlets/{outlet_id}/conversations    (live queue)
```

The existing flat endpoints (`GET /appointments`, `GET /employees`, `GET /customers`, `GET /chat/conversations`) remain unchanged for `admin` use and do **not** gain an `outlet_id` query param.

**Rationale:** Dedicated routes make the access contract explicit and unambiguous — the resource hierarchy (`outlet → appointments`) is encoded in the URL rather than a query parameter that could be omitted. It is also consistent with `GET /outlets/{id}/services` and `GET /outlets/{id}/closures` which are already part of this change.

**Auth enforcement on outlet-scoped routes:**
- `admin` role → always permitted, returns data filtered to that outlet
- `outlet_admin` role → permitted only if `outlet_id` is in the caller's `outlet_ids`; otherwise HTTP 403
- `staff` role → HTTP 403 (staff use the flat `/appointments` endpoint scoped by employee)
- Missing / invalid outlet → HTTP 404

The `outlet_id` parameter is never optional on these routes. The frontend always provides the `selectedOutletId` from `OutletContext`.

### D11 — Backend: `require_staff_scope` dependency enforces server-side employee scoping

**Decision:** A `require_staff_scope` FastAPI dependency is added in this change (not deferred). When a `staff` user calls `GET /appointments`, the dependency intercepts the request and enforces `employee_id = current_user.employee_id` in the query regardless of what the client sends. Attempting to fetch another employee's appointments returns HTTP 403.

**Rationale:** Client-side filtering is insufficient for a security boundary — a staff user could manually craft a request with a different `employee_id`. Server-side enforcement is the correct layer. The dependency is lightweight: check `user.role == staff`, override `employee_id` param with `user.employee_id`, raise 403 if `user.employee_id` is null.

**Scope:** Applied only to `GET /appointments`. Staff do not access any other list endpoints directly.

## Risks / Trade-offs

**[Risk] Outlet scope derived from employee link can be stale if outlet assignments change between login and session expiry**
→ Mitigation: `GET /auth/me` is called on every page load (not just login) to refresh `outlet_ids`. The outlet context re-initialises from the fresh value.

**[Risk] Closure migration (`date` → `from_date`/`to_date`) is a breaking change to any external consumer of the `ClosureCreate` or `ClosureOut` API schema**
→ Mitigation: The API is currently only consumed by the internal frontend. No external integration exists. The migration is coordinated (backend + frontend deployed together).

**[Risk] `absence-means-active` semantics for `outlet_services` mean that a new outlet automatically has all services active without any explicit opt-in**
→ Mitigation: This matches the expected default behaviour (new outlets inherit all global services). Outlet admins can deactivate services they don't offer. If the default should be opt-in, that can be changed in a follow-up migration.

**[Risk] `outletId` prop threading through existing page components adds prop surface area and conditional branches**
→ Mitigation: The prop is optional and defaults to `undefined` (no filter). Existing `/admin/*` usage passes nothing; only the `/outlet/*` wrappers pass the value. The number of conditional branches per component is small (1–2 per component).

**[Risk] Multi-day calendar merge logic in the frontend may produce incorrect spans if the API returns blocks out of order**
→ Mitigation: The merge function sorts by `date` within each group before scanning for runs. The API already sorts by `(date, employee_id, start_time)` but the frontend sort is defensive.

**[Risk] `require_staff_scope` dependency silently overrides a client-supplied `employee_id` param rather than rejecting it**
→ Mitigation: The dependency replaces (not rejects) the param so that legitimate staff clients that pass their own employee_id still work correctly. A mismatch between the passed value and the user's employee_id is logged for auditing.

## Migration Plan

**Deployment order (backend before frontend):**

1. Apply Alembic migration 1: `business_closures` date-range columns (add `from_date`/`to_date`, backfill, drop `date`, drop unique constraint)
2. Apply Alembic migration 2: create `outlet_services` table
3. Update `tests/conftest.py` and `tests/integration/conftest.py` `ALL_TABLES` / `_ALL_TABLES` (add `outlet_services`)
4. Run `make test-db-migrate` and `make test`
5. Deploy backend — new endpoints live, `ClosureCreate` schema now requires `from_date`/`to_date`
6. Deploy frontend — new route tree, role guards, outlet context, updated closure form

**Rollback:**
- Frontend rollback: redeploy previous frontend build (no state changes)
- Backend rollback: run `alembic downgrade -1` twice (reverses `outlet_services` then restores `date` column on `business_closures`). Rows with multi-day ranges will have `date` set to `from_date`.

## Open Questions

*(None — all design questions resolved.)*

**Previously open, now decided:**
1. `outlet_admin` scoping on list endpoints → dedicated routes under `/outlets/{outlet_id}/`; `outlet_id` is never optional for outlet_admin callers (D10).
2. Outlet select screen → dedicated `/outlet/select` route (not a modal) per D9.
3. `staff` appointment scoping at the server → `require_staff_scope` dependency implemented in this change (D11).
