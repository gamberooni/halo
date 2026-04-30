## ADDED Requirements

### Requirement: System defines three user roles
The system SHALL define a `UserRole` string enum with values `admin`, `outlet_admin`, and `staff` in `booking_agent.domain.auth.models`. The `outlet_admin` role is stored as the plain string `"outlet_admin"` in the `role` column (no DB migration required). All three values SHALL be valid for login, route access, and user management.

#### Scenario: outlet_admin role accepted at login
- **WHEN** a user with `role = "outlet_admin"` authenticates via `POST /auth/login`
- **THEN** the login response includes `role: "outlet_admin"` in the `user` object

#### Scenario: Invalid role rejected at user creation
- **WHEN** an admin attempts to create a user with `role = "superuser"`
- **THEN** the API returns HTTP 422

### Requirement: Post-login redirect is role-dependent
The frontend SHALL redirect the user to the correct view immediately after successful login based on their role. `admin` SHALL redirect to `/admin`. `outlet_admin` with a single assigned outlet SHALL redirect to `/outlet/appointments`. `outlet_admin` with multiple outlets SHALL redirect to `/outlet/select`. `staff` SHALL redirect to `/staff/appointments`.

#### Scenario: Admin redirected to /admin
- **WHEN** a user with `role = "admin"` logs in
- **THEN** the browser navigates to `/admin`

#### Scenario: Outlet admin with one outlet redirected to /outlet/appointments
- **WHEN** a user with `role = "outlet_admin"` and one assigned outlet logs in
- **THEN** the browser navigates to `/outlet/appointments` with that outlet pre-selected

#### Scenario: Outlet admin with multiple outlets redirected to outlet picker
- **WHEN** a user with `role = "outlet_admin"` and two or more assigned outlets logs in
- **THEN** the browser navigates to `/outlet/select` showing an outlet selection screen

#### Scenario: Staff redirected to /staff/appointments
- **WHEN** a user with `role = "staff"` logs in
- **THEN** the browser navigates to `/staff/appointments`

### Requirement: Route guards enforce role-based access
The `ProtectedRoute` component SHALL accept an optional `allowedRoles` prop (`UserRole[]`). When a user navigates to a route whose `allowedRoles` does not include their role, they SHALL be redirected to their role's home route rather than a generic error page. Unauthenticated users SHALL always be redirected to `/admin/login`.

#### Scenario: Staff cannot access /admin routes
- **WHEN** a `staff` user navigates directly to `/admin/employees`
- **THEN** they are redirected to `/staff/appointments`

#### Scenario: outlet_admin cannot access /admin routes
- **WHEN** an `outlet_admin` user navigates directly to `/admin/outlets`
- **THEN** they are redirected to `/outlet/appointments`

#### Scenario: Unauthenticated user redirected to login
- **WHEN** an unauthenticated user navigates to any protected route
- **THEN** they are redirected to `/admin/login`

### Requirement: Sidebar navigation items are scoped by role
The `AdminLayout` sidebar SHALL only render nav items that are accessible to the logged-in user's role. The full mapping is:

| Nav item       | admin | outlet_admin | staff |
|----------------|-------|--------------|-------|
| Appointments   | ✓     | ✓            | ✓     |
| Outlets        | ✓     |              |       |
| Closures       | ✓     |              |       |
| Employees      | ✓     | ✓            |       |
| Services       | ✓     | ✓            |       |
| Customers      | ✓     | ✓            |       |
| Availability   | ✓     | ✓            |       |
| Live Queue     | ✓     | ✓            |       |
| Templates      | ✓     |              |       |
| Blasts         | ✓     |              |       |
| Users          | ✓     |              |       |

#### Scenario: outlet_admin only sees scoped nav items
- **WHEN** an `outlet_admin` user is logged in and the sidebar renders
- **THEN** only Appointments, Employees, Services, Customers, Availability, and Live Queue links are visible

#### Scenario: staff only sees Appointments
- **WHEN** a `staff` user is logged in and the sidebar renders
- **THEN** only the Appointments link is visible

### Requirement: Global admin can enter any outlet's view
An `admin` user SHALL be able to navigate to any `/outlet/*` route to view that outlet as an outlet admin would. When an `admin` is on any `/outlet/*` route, a "Return to Admin Dashboard" button SHALL be visible at the top of the sidebar. Clicking it SHALL navigate to `/admin`.

#### Scenario: Admin browses to outlet view and sees return button
- **WHEN** an `admin` navigates to `/outlet/appointments`
- **THEN** a "Return to Admin Dashboard" button appears at the top of the sidebar

#### Scenario: Return button navigates back to /admin
- **WHEN** the admin clicks "Return to Admin Dashboard"
- **THEN** the browser navigates to `/admin`

#### Scenario: Return button not shown for non-admin
- **WHEN** an `outlet_admin` is on `/outlet/appointments`
- **THEN** the "Return to Admin Dashboard" button is not rendered

### Requirement: Outlet switcher appears for multi-outlet users
When an `outlet_admin` (or `admin` browsing the outlet view) has access to more than one outlet, an outlet-switcher control SHALL appear at the top of the sidebar. Selecting a different outlet SHALL update the `selectedOutletId` in the outlet context and trigger a re-fetch of all outlet-scoped pages.

#### Scenario: Outlet switcher shown for multi-outlet user
- **WHEN** an `outlet_admin` with two outlets is logged in
- **THEN** an outlet name dropdown or button group appears at the top of the sidebar

#### Scenario: Switching outlet refreshes scoped data
- **WHEN** the user selects a different outlet in the switcher
- **THEN** the current page re-fetches data filtered to the newly selected outlet

#### Scenario: Single-outlet user sees no switcher
- **WHEN** an `outlet_admin` with exactly one outlet is logged in
- **THEN** the outlet switcher is not rendered; the outlet name MAY be shown as a static label
