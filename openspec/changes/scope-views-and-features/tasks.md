## 1. Backend — Add `outlet_admin` Role

- [x] 1.1 Add `OUTLET_ADMIN = "outlet_admin"` to `UserRole` enum in `src/booking_agent/domain/auth/models.py`
- [x] 1.2 Add `outlet_ids: list[str] = []` field to `User` domain model in `src/booking_agent/domain/auth/models.py`
- [x] 1.3 Add `outlet_ids: list[str] = []` to `UserBasicOut` and `UserOut` in `src/booking_agent/api/models/auth.py`
- [x] 1.4 Update `UserDAO.get_by_id` and `UserDAO.list_all` to populate `outlet_ids` by joining `employee_outlets` via the user's `employee_id`
- [x] 1.5 Update `POST /auth/login` route to populate `outlet_ids` on the returned `UserBasicOut`
- [x] 1.6 Add `GET /auth/me` endpoint in `src/booking_agent/api/routes/auth.py` returning `UserBasicOut` with `outlet_ids`
- [x] 1.7 Update admin-only route dependency to also permit `outlet_admin` where appropriate; add `require_outlet_admin_or_admin` dependency for outlet-scoped endpoints

## 2. Backend — Employee `outlet_ids` Surface

- [x] 2.1 Add `outlet_ids: list[str] = []` field to `Employee` domain model in `src/booking_agent/domain/employees/models.py`
- [x] 2.2 Add `list_outlets(employee_id: str) -> list[str]` method to `EmployeeDAO`
- [x] 2.3 Add `assign_outlet(employee_id, outlet_id) -> None` and `unassign_outlet(employee_id, outlet_id) -> None` methods to `EmployeeDAO`
- [x] 2.4 Update all `EmployeeDAO` fetch methods (`get_by_id`, `get_by_email`, `list_all`) to populate `outlet_ids`
- [x] 2.5 Add `outlet_ids: list[str] = []` to `EmployeeOut` in `src/booking_agent/api/models/employees.py`
- [x] 2.6 Update employee API routes to populate `outlet_ids` on all `EmployeeOut` responses
- [x] 2.7 Add `outlet_id` optional query param to `GET /employees` to filter by outlet membership
- [x] 2.8 Add outlet assignment endpoints: `POST /employees/{id}/outlets/{outlet_id}` and `DELETE /employees/{id}/outlets/{outlet_id}`

## 3. Backend — Closure Date-Range Migration

- [x] 3.1 Generate Alembic migration: add `from_date` and `to_date` columns to `business_closures` with temporary defaults
- [x] 3.2 Add data migration step in `upgrade()`: `UPDATE business_closures SET from_date = date, to_date = date`
- [x] 3.3 Add `ALTER TABLE business_closures ALTER COLUMN from_date DROP DEFAULT` and same for `to_date` after backfill
- [x] 3.4 Drop `date` column and drop `uq_business_closures_outlet_date` unique constraint in `upgrade()`
- [x] 3.5 Implement `downgrade()`: add `date` column, backfill from `from_date`, drop `from_date`/`to_date`, restore unique constraint
- [x] 3.6 Update `BusinessClosure` domain model: replace `date: date` with `from_date: date` and `to_date: date`
- [x] 3.7 Update `ClosureCreate` DTO: replace `date` with `from_date` and `to_date`; add validation that `to_date >= from_date`
- [x] 3.8 Update `ClosureOut` DTO: replace `date` with `from_date` and `to_date`
- [x] 3.9 Update `BusinessClosureDAO` list query to use overlap filter: `from_date <= :to AND to_date >= :from`
- [x] 3.10 Update `AvailabilityService.list_calendar_blocks()` closure lookup from `date = :d` to `from_date <= :d AND to_date >= :d`
- [ ] 3.11 Run `make test-db-migrate` to apply migration to the test DB
- [ ] 3.12 Verify `_ALL_TABLES` in `tests/conftest.py` and `ALL_TABLES` in `tests/integration/conftest.py` still include `business_closures` (column-only change, no new table needed)

## 4. Backend — `outlet_services` Table and API

- [x] 4.1 Generate Alembic migration: create `outlet_services` table with `(outlet_id, service_id)` PK, `is_active BOOLEAN DEFAULT TRUE`, FKs with CASCADE
- [ ] 4.2 Add `outlet_services` to `_ALL_TABLES` in `tests/conftest.py` and `ALL_TABLES` in `tests/integration/conftest.py`
- [ ] 4.3 Run `make test-db-migrate` to apply migration to the test DB
- [x] 4.4 Add `OutletServiceORM` mapped class to `src/booking_agent/infrastructure/orm.py`
- [x] 4.5 Create `OutletService` domain model (or dataclass) with `outlet_id`, `service_id`, `is_active`
- [x] 4.6 Create `OutletServiceDAO` with `list_for_outlet(outlet_id) -> list[OutletService]` and `upsert(outlet_id, service_id, is_active) -> OutletService`
- [x] 4.7 Add `OutletServiceOut` DTO (extends `ServiceOut` with `outlet_is_active: bool`) in API models
- [x] 4.8 Add `GET /outlets/{outlet_id}/services` route: LEFT JOIN `services` with `outlet_services`, return `OutletServiceOut` list (admin or outlet_admin)
- [x] 4.9 Add `PATCH /outlets/{outlet_id}/services/{service_id}` route: upsert overlay, return `OutletServiceOut`; return HTTP 409 if `services.is_active = false`

## 5. Backend — Dedicated Outlet-Scoped Routes

- [x] 5.1 Add `GET /outlets/{outlet_id}/appointments` route: returns appointments for employees in that outlet; requires `admin` or `outlet_admin` (must own outlet); outlet_admin ownership check via `require_outlet_admin_or_admin` + outlet_id verification
- [x] 5.2 Add `GET /outlets/{outlet_id}/employees` route: returns employees assigned to that outlet; same auth enforcement
- [x] 5.3 Add `GET /outlets/{outlet_id}/customers` route: returns customers with at least one appointment at that outlet; same auth enforcement
- [x] 5.4 Add `GET /outlets/{outlet_id}/conversations` route: returns live-queue conversations for that outlet; same auth enforcement
- [x] 5.5 Add `require_staff_scope` FastAPI dependency in `src/booking_agent/api/deps.py`: for `staff` role, overrides `employee_id` param with `current_user.employee_id`; returns HTTP 403 if `current_user.employee_id` is null; no-op for `admin` and `outlet_admin`
- [x] 5.6 Apply `require_staff_scope` dependency to the existing `GET /appointments` endpoint

## 6. Backend — Tests

- [ ] 6.1 Write unit tests for `outlet_admin` role acceptance in `UserRole` enum and `UserDAO`
- [ ] 6.2 Write integration tests for `GET /auth/me` endpoint
- [ ] 6.3 Write integration tests for closure date-range overlap query in `BusinessClosureDAO`
- [ ] 6.4 Write integration tests for `OutletServiceDAO.upsert` (create and update paths)
- [ ] 6.5 Write integration tests for `GET /outlets/{id}/services` (no override → `outlet_is_active=true`, override → correct value, globally inactive excluded)
- [ ] 6.6 Write integration tests for `PATCH /outlets/{id}/services/{service_id}` (deactivate, 409 on globally inactive)
- [ ] 6.7 Write integration tests for `GET /outlets/{outlet_id}/appointments` (outlet_admin can access own, 403 for other, 403 for staff)
- [ ] 6.8 Write integration tests for `GET /outlets/{outlet_id}/employees` and `GET /outlets/{outlet_id}/customers`
- [ ] 6.9 Write integration tests for `require_staff_scope` dependency (staff overridden to own employee_id, 403 when null, admin unaffected)
- [ ] 6.10 Run `make test` and fix any failures

## 7. Frontend — Auth Context and Role Types

- [x] 7.1 Add `"outlet_admin"` to the `UserRole` type union in `src/lib/auth.tsx`
- [x] 7.2 Add `outlet_ids: string[]` field to the stored user type (`UserOut` / `UserBasicOut`) in `src/lib/auth.tsx`
- [x] 7.3 Update `AuthProvider` to persist `outlet_ids` to `localStorage` alongside the token and restore on mount
- [x] 7.4 Add `GET /auth/me` call on `AuthProvider` mount (after restoring token from localStorage) to refresh user data including `outlet_ids`
- [x] 7.5 Update `LoginPage` post-login redirect logic: `admin` → `/admin`, `outlet_admin` with one outlet → `/outlet/appointments`, `outlet_admin` with multiple → `/outlet/select`, `staff` → `/staff/appointments`

## 8. Frontend — Outlet Context

- [x] 8.1 Create `src/lib/outletContext.tsx` with `OutletContext`, `OutletProvider`, and `useOutlet` hook
- [x] 8.2 `OutletProvider` initialises `selectedOutletId` from `auth.outlet_ids[0]` on mount
- [x] 8.3 `OutletProvider` exposes `setSelectedOutletId` to allow the switcher to change the active outlet
- [x] 8.4 Wrap `/outlet/*` route subtree with `OutletProvider` in `App.tsx`

## 9. Frontend — Route Structure and Guards

- [x] 9.1 Update `ProtectedRoute` to accept `allowedRoles?: UserRole[]`; redirect unauthorised role to their home route instead of login
- [x] 9.2 Restructure `App.tsx` route tree into three protected subtrees: `/admin/*` (admin only), `/outlet/*` (admin + outlet_admin), `/staff/*` (all roles)
- [x] 9.3 Add `/outlet/select` route rendering an `OutletSelectPage` (list of the user's outlets as selectable cards)
- [x] 9.4 Add root `/` redirect: unauthenticated → `/admin/login`, authenticated → role-based home route
- [x] 9.5 Wire `UsersPage` into the router at `/admin/users`
- [x] 9.6 Wire `ChangePasswordPage` into the router at `/admin/change-password`

## 10. Frontend — AdminLayout Role-Scoped Nav

- [x] 10.1 Update `AdminLayout` nav items to be role-conditional: show only items permitted for the current `user.role`
- [x] 10.2 Add "Closures" nav item pointing to `/admin/closures` (admin only)
- [x] 10.3 Add "Users" nav item pointing to `/admin/users` (admin only)
- [x] 10.4 Add outlet-switcher UI at the top of the sidebar: renders when `user.outlet_ids.length > 1` (or when admin is in outlet view with multiple outlets); calls `setSelectedOutletId` on change
- [x] 10.5 Add "Return to Admin Dashboard" button at the top of the sidebar: renders only when `user.role === "admin"` and `location.pathname.startsWith("/outlet")`; navigates to `/admin` on click
- [x] 10.6 Update nav link `href` values for outlet-scoped pages to use `/outlet/*` prefix when rendered in outlet view

## 11. Frontend — Multi-Day Calendar Spans

- [x] 11.1 Extract a `mergeCalendarBlocks(blocks: CalendarBlock[]) -> MergedBlock[]` pure function in `src/pages/admin/availability/ScheduleCalendar.tsx` (or a sibling utility file)
- [x] 11.2 Implement merge logic: sort by `(employee_id, type, entity_id, date)`; scan for consecutive date runs within each group key `${employee_id}::${type}::${leave_id ?? closure_id ?? notes ?? ""}`
- [x] 11.3 Exclude `type = "schedule"` and `type = "rule"` with `is_day_off = false` from merging (working blocks stay per-day)
- [x] 11.4 Map merged blocks to FullCalendar events with `start = first_date`, `end = last_date + 1 day` (exclusive end), `allDay = true`
- [x] 11.5 Ensure merged leave events retain click-to-delete handler using the shared `leave_id`
- [x] 11.6 Ensure merged closure events retain informational-only click handler (no delete)

## 12. Frontend — Closures Page

- [x] 12.1 Create `src/pages/admin/closures/ClosuresPage.tsx` with table: Outlet, Name, From, To, Type, Actions
- [x] 12.2 Add outlet filter dropdown at the top of the page (fetches `/outlets` on mount)
- [x] 12.3 Implement "Add Closure" Sheet form: outlet selector, name, from_date, to_date (with `to_date >= from_date` validation), closure type, notes
- [x] 12.4 Implement edit closure: pre-populate Sheet form from selected row; call `PUT` or `DELETE + POST` as appropriate
- [x] 12.5 Implement delete closure: confirmation dialog → `DELETE /outlets/{outlet_id}/closures/{closure_id}`
- [x] 12.6 Remove the entire Closures section from `OutletsPage` outlet detail Sheet; add a link/button directing to `/admin/closures`
- [x] 12.7 Add `/admin/closures` route in `App.tsx` and "Closures" link in `AdminLayout` nav (already covered in task 10.2 — verify wired)

## 13. Frontend — Employees Page Updates

- [x] 13.1 Add `outlet_ids: string[]` to the frontend `Employee` type
- [x] 13.2 Add "Outlets" column to `EmployeesPage` table showing outlet name badges (fetch outlet names from `/outlets` once on mount)
- [x] 13.3 Accept `outletId?: string` and `hideOutletColumn?: boolean` and `hideOutletAssignment?: boolean` props on `EmployeesPage`
- [x] 13.4 When `outletId` is set, pass `?outlet_id=` to `GET /employees` to filter displayed employees
- [x] 13.5 When `hideOutletColumn` is true, omit the Outlets column from the table
- [x] 13.6 Add "Outlet Assignments" checkbox section to the employee edit Sheet (hidden when `hideOutletAssignment` is true)
- [x] 13.7 On save in edit Sheet, call `POST /employees/{id}/outlets/{outlet_id}` / `DELETE /employees/{id}/outlets/{outlet_id}` for changed outlet assignments

## 14. Frontend — Outlet View Pages

- [x] 14.1 Create `src/pages/outlet/` directory structure; add an `OutletLayout` wrapper that reads `selectedOutletId` from `OutletContext` and passes it as a prop to child pages
- [x] 14.2 Wire `/outlet/appointments` → `<AppointmentsPage outletId={selectedOutletId} />` (employee selector in new appointment form pre-filtered to outlet employees)
- [x] 14.3 Wire `/outlet/employees` → `<EmployeesPage outletId={selectedOutletId} hideOutletColumn hideOutletAssignment />`
- [x] 14.4 Create `src/pages/outlet/services/OutletServicesPage.tsx`: fetches `GET /outlets/{outletId}/services`, renders table with name/description/duration and a toggle switch per row calling `PATCH /outlets/{outletId}/services/{serviceId}`
- [x] 14.5 Implement optimistic toggle update in `OutletServicesPage`: revert on API failure, show error toast
- [x] 14.6 Wire `/outlet/services` → `<OutletServicesPage outletId={selectedOutletId} />`
- [x] 14.7 Wire `/outlet/customers` → `<CustomersPage outletId={selectedOutletId} />`; update `CustomersPage` to accept and pass `outletId` filter
- [x] 14.8 Wire `/outlet/availability` → `<AvailabilityPage outletId={selectedOutletId} />`; ensure employee filter and calendar tab pass `outlet_id`
- [x] 14.9 Wire `/outlet/live-queue` → `<LiveQueuePage outletId={selectedOutletId} />`; update `LiveQueuePage` to accept and pass `outlet_id` filter
- [x] 14.10 Create `src/pages/outlet/OutletSelectPage.tsx`: card grid of the user's outlets; selecting one sets `selectedOutletId` and navigates to `/outlet/appointments`

## 15. Frontend — Staff View

- [x] 15.1 Create `src/pages/staff/` directory; wire `/staff/appointments` → `<AppointmentsPage employeeId={auth.user.employee_id} hideEmployeeFilter />`
- [x] 15.2 Update `AppointmentsPage` to accept `employeeId?: string` prop; when set, pass `?employee_id=` on all appointment fetches and ignore any URL employee_id param
- [x] 15.3 Update `AppointmentsPage` to accept `hideEmployeeFilter?: boolean`; when true, hide the employee multi-select filter UI
- [x] 15.4 Add empty state to the staff appointments view when `auth.user.employee_id` is null: show "Your account is not linked to an employee record. Please contact your administrator."

## 16. Frontend — UsersPage `outlet_admin` Support

- [ ] 16.1 Add `"outlet_admin"` option ("Outlet Admin") to the role dropdown in `UsersPage` create and edit forms
- [ ] 16.2 When role is `outlet_admin`, mark the employee selector as required; disable the submit button if no employee is selected
- [ ] 16.3 Add a warning banner in the create/edit Sheet if the selected employee has `outlet_ids.length === 0`: "This employee has no outlet assignments. Assign them to at least one outlet first."
- [ ] 16.4 Verify `UsersPage` is rendered at `/admin/users` (covered by task 9.5 — confirm navigation works)

## 17. Final Integration and Verification

- [ ] 17.1 Run `uv run ruff check src/ tests/` and fix any linting errors
- [ ] 17.2 Run `uv run ruff format src/ tests/` to apply formatting
- [ ] 17.3 Run `uv run ty check` and fix any type errors
- [ ] 17.4 Run `make test` against the test DB and fix any failures
- [ ] 17.5 Manual smoke test: log in as `admin`, verify all nav items present, enter outlet view, verify "Return to Admin Dashboard" button, switch outlets
- [ ] 17.6 Manual smoke test: log in as `outlet_admin`, verify scoped nav, verify appointments/employees/services/customers/availability/live-queue all filtered to outlet
- [ ] 17.7 Manual smoke test: log in as `staff`, verify only Appointments nav, verify only own appointments shown
- [ ] 17.8 Manual smoke test: create a multi-day closure via `/admin/closures`, verify it appears as a spanning banner in the availability calendar
- [ ] 17.9 Manual smoke test: deactivate a service at the outlet level via `/outlet/services`, verify it no longer appears in booking employee selector for that outlet
