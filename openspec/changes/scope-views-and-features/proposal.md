## Why

The application currently has a single flat admin view with no role-based scoping — all authenticated users see all data for all outlets, and there is no concept of an outlet-level admin or a staff-only appointment view. As the platform grows to support multiple outlets with distinct managers and staff, this creates both a security gap (staff can see other outlets' data) and a UX problem (too much noise). This change introduces three clearly-scoped views (global admin, outlet admin, staff), adds a proper `outlet_admin` role, and fixes several UX regressions: multi-day leave/closure events render as disconnected per-day chips instead of spanning banners, outlet closures have no dedicated management page, and outlet-level service activation does not exist.

## What Changes

- **BREAKING** — `business_closures` table: drop single `date` column, replace with `from_date` + `to_date` date range columns. Existing rows are migrated (`from_date = date`, `to_date = date`). The unique constraint `uq_business_closures_outlet_date` is removed (overlapping ranges are allowed).
- Add `outlet_admin` to the `UserRole` enum (no DB migration needed — role stored as plain string).
- New `outlet_services` join table: per-outlet activation/deactivation of globally-defined services.
- `EmployeeOut` and `UserBasicOut` gain `outlet_ids: list[str]` derived from `employee_outlets`.
- New `GET /auth/me` endpoint so the frontend can re-hydrate auth state on refresh.
- New `GET /outlets/{id}/services` and `PATCH /outlets/{id}/services/{service_id}` endpoints.
- Frontend: three role-scoped views within a single SPA — `/admin/*`, `/outlet/*`, `/staff/*` — with role-based nav and route guards.
- Frontend: outlet-switcher UI in the sidebar for `outlet_admin` users assigned to multiple outlets; global admin gets a "Return to Admin Dashboard" button when browsing `/outlet/*`.
- Frontend: multi-day leave and closure calendar events merge into single spanning FullCalendar banners instead of per-day chips.
- Frontend: closures moved to a dedicated `/admin/closures` page (removed from the outlet detail sheet).
- Frontend: employees table gains an "Outlets" column showing badge(s) per assigned outlet.
- Frontend: `UsersPage` and `ChangePasswordPage` wired into the router (currently orphaned).

## Capabilities

### New Capabilities

- `role-based-views`: Three-tier role system (admin / outlet_admin / staff) with scoped routing, role-driven sidebar navigation, outlet switcher, and admin-to-outlet navigation. Covers `UserRole` enum addition, route guards, `ProtectedRoute` changes, and post-login redirect logic.
- `outlet-admin-view`: The `/outlet/*` route subtree — appointments, employees, services, customers, availability, and live queue all filtered to the selected outlet. Includes outlet context provider and outlet-switcher UI.
- `staff-view`: The `/staff/*` route subtree — appointments filtered to the logged-in employee only, read-only.
- `outlet-service-activation`: Per-outlet service activation/deactivation overlay on top of globally-defined services. Covers new `outlet_services` table, domain model, DAO, API endpoints, and the `OutletServicesPage` frontend component.
- `closure-management`: Dedicated closures admin page (`/admin/closures`) with date-range support (from_date / to_date). Covers DB migration, domain/DAO/API changes, and new frontend page.
- `multi-day-calendar-spans`: FullCalendar correctly renders multi-day leave and closure periods as single spanning banners by merging consecutive per-day API blocks on the frontend.

### Modified Capabilities

- `employee-management`: `EmployeeOut` gains `outlet_ids: list[str]`; employees table shows an Outlets column; edit sheet includes outlet assignment checkboxes. Existing employee CRUD requirements are otherwise unchanged.
- `user-auth`: `UserBasicOut` / `UserOut` gain `outlet_ids: list[str]`; new `GET /auth/me` endpoint added; `outlet_admin` becomes a valid role value. Login redirect logic changes based on role.
- `calendar-management`: Closure lookup in the availability calendar service changes from single-date equality to date-range overlap. Frontend `ScheduleCalendar` merges consecutive blocks into spanning events.

## Impact

**Backend**
- `src/booking_agent/domain/auth/models.py` — `UserRole` enum
- `src/booking_agent/api/models/auth.py` — `UserBasicOut`, `UserOut`
- `src/booking_agent/api/routes/auth.py` — new `GET /auth/me`
- `src/booking_agent/domain/closures/` — models, DAO, service
- `src/booking_agent/domain/availability/service.py` — closure calendar lookup
- `src/booking_agent/domain/employees/` — `Employee` model, `EmployeeDAO`, `EmployeeOut`
- New domain area: `src/booking_agent/domain/outlet_services/` (or extend outlets domain)
- `alembic/versions/` — two new migrations: closure date-range, outlet_services table
- `tests/conftest.py` + `tests/integration/conftest.py` — update `ALL_TABLES` / `_ALL_TABLES`

**Frontend**
- `src/lib/auth.tsx` — role types, outlet_ids, selectedOutletId context
- `src/pages/admin/App.tsx` — route restructure (`/admin/*`, `/outlet/*`, `/staff/*`)
- `src/pages/admin/layout/AdminLayout.tsx` — role-scoped nav, outlet switcher, return button
- `src/pages/admin/availability/ScheduleCalendar.tsx` — multi-day span merge logic
- New: `src/pages/admin/closures/ClosuresPage.tsx`
- New: `src/pages/outlet/` — outlet-scoped page wrappers
- New: `src/pages/staff/` — staff appointment view
- New: `src/pages/outlet/services/OutletServicesPage.tsx`
- `src/pages/admin/employees/EmployeesPage.tsx` — outlet column + assignment UI
- `src/pages/admin/App.tsx` — wire in `UsersPage`, `ChangePasswordPage`
