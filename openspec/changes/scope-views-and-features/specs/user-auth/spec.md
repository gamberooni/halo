## MODIFIED Requirements

### Requirement: User entity stores admin and staff accounts
The system SHALL define a `UserRole` string enum (`admin`, `outlet_admin`, `staff`) and a `User` Pydantic `BaseModel` in `booking_agent.domain.auth.models` with fields: `id: str`, `email: str`, `password_hash: str`, `role: UserRole`, `employee_id: str | None`, `is_active: bool`, `must_change_password: bool`, `employee_name: str | None`, `outlet_ids: list[str]`, `created_at: datetime`, `updated_at: datetime`. The `outlet_ids` field SHALL be populated at query time from `employee_outlets` via the linked `employee_id` (empty list if no employee link). The model SHALL expose a `new(email, password_hash, role, employee_id)` classmethod and `to_orm()`.

#### Scenario: Admin user has empty outlet_ids
- **WHEN** a `User` with `role = "admin"` and `employee_id = null` is fetched
- **THEN** `outlet_ids = []`

#### Scenario: outlet_admin user has outlet_ids from employee link
- **WHEN** a `User` with `role = "outlet_admin"` is linked to employee `"e1"` who belongs to outlets `"o1"` and `"o2"`
- **THEN** `outlet_ids = ["o1", "o2"]`

### Requirement: Login endpoint issues access and refresh tokens
The system SHALL expose `POST /auth/login` accepting `{ email: str, password: str }`. On success it SHALL return `{ access_token: str, token_type: "bearer", must_change_password: bool, user: UserBasicOut }` in the body and set a `refresh_token` HttpOnly cookie (7-day expiry, `SameSite=strict`). `UserBasicOut` SHALL include `outlet_ids: list[str]` populated from the user's linked employee's outlet assignments. On failure it SHALL return HTTP 401.

#### Scenario: Login response includes outlet_ids for outlet_admin
- **WHEN** an `outlet_admin` user logs in and their employee is assigned to outlet `"o1"`
- **THEN** the login response `user` object includes `outlet_ids: ["o1"]`

#### Scenario: Login response includes empty outlet_ids for admin
- **WHEN** an `admin` user logs in
- **THEN** the login response `user` object includes `outlet_ids: []`

## ADDED Requirements

### Requirement: GET /auth/me returns current user with outlet_ids
The system SHALL expose `GET /auth/me` (Bearer token required). It SHALL call `get_current_user`, populate `outlet_ids` from the linked employee's outlets, and return `UserBasicOut` including `outlet_ids`. This endpoint allows the frontend to re-hydrate auth state on page refresh.

#### Scenario: /auth/me returns correct user data
- **WHEN** a valid Bearer token is sent to `GET /auth/me`
- **THEN** the response matches the user's current profile including `role`, `employee_id`, `employee_name`, and `outlet_ids`

#### Scenario: /auth/me returns 401 for missing token
- **WHEN** `GET /auth/me` is called without an Authorization header
- **THEN** HTTP 401 is returned

### Requirement: outlet_admin role enforced at protected route level
The `get_current_user` dependency SHALL accept `outlet_admin` as a valid role. A new `require_outlet_admin_or_admin` dependency SHALL raise `HTTPException(403)` if the user's role is `staff`. Outlet-scoped API routes (`GET /outlets/{outlet_id}/appointments`, `GET /outlets/{outlet_id}/employees`, `GET /outlets/{outlet_id}/customers`, `GET /outlets/{outlet_id}/conversations`) SHALL use this dependency and SHALL additionally verify that the `outlet_id` path parameter is in the caller's `outlet_ids`; if not, HTTP 403 is returned.

#### Scenario: outlet_admin can access their own outlet's appointments
- **WHEN** an `outlet_admin` with `outlet_ids = ["o1"]` calls `GET /outlets/o1/appointments`
- **THEN** the request is processed (HTTP 200) and only appointments for outlet `"o1"` are returned

#### Scenario: outlet_admin cannot access a different outlet's appointments
- **WHEN** an `outlet_admin` with `outlet_ids = ["o1"]` calls `GET /outlets/o2/appointments`
- **THEN** HTTP 403 is returned

#### Scenario: staff cannot access outlet-scoped routes
- **WHEN** a `staff` user calls `GET /outlets/o1/appointments`
- **THEN** HTTP 403 is returned

#### Scenario: admin can access any outlet's appointments
- **WHEN** an `admin` calls `GET /outlets/o1/appointments`
- **THEN** the request is processed (HTTP 200)

### Requirement: UsersPage wired into admin router
The `UsersPage` component SHALL be added to the admin router at `/admin/users` and SHALL appear in the sidebar nav for `admin` users only. The create/edit user form SHALL include `outlet_admin` as a role option. When `role = outlet_admin` is selected, the employee selector SHALL be marked as required (outlet scope is derived from `employee_id → employee_outlets`).

#### Scenario: outlet_admin role option appears in user create form
- **WHEN** an admin opens the create user Sheet
- **THEN** the role dropdown includes "Outlet Admin" as an option alongside "Admin" and "Staff"

#### Scenario: Employee field required when role is outlet_admin
- **WHEN** an admin selects "Outlet Admin" in the role dropdown
- **THEN** the employee selector becomes required and the submit button is disabled until an employee is selected

### Requirement: ChangePasswordPage wired into admin router
The `ChangePasswordPage` component SHALL be added to the admin router at `/admin/change-password`. It SHALL be accessible to all authenticated roles.

#### Scenario: Change password page accessible to all roles
- **WHEN** a `staff` user navigates to `/admin/change-password`
- **THEN** the page renders the change password form
