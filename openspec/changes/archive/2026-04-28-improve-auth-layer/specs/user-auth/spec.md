## ADDED Requirements

### Requirement: Token blacklist stores revoked refresh tokens
The system SHALL define a `TokenBlacklist` SQLAlchemy model with columns: `jti: str` (primary key, a UUID7 or UUID4 JWT ID), `expires_at: datetime` (indexed, when the blacklist entry naturally expires). A corresponding Alembic migration SHALL create the `token_blacklist` table.

#### Scenario: Blacklist table is created by migration
- **WHEN** `alembic upgrade head` is run
- **THEN** the `token_blacklist` table exists with `jti` and `expires_at` columns

### Requirement: Tokens include a JWT ID (jti) claim
`create_access_token` and `create_refresh_token` SHALL include a `jti` claim in the JWT payload — a unique identifier (UUID4) for each issued token. The `jti` SHALL be generated using Python's `uuid.uuid4()`.

#### Scenario: Access token includes jti
- **WHEN** `create_access_token(user)` is called
- **THEN** the resulting JWT payload contains a unique `jti` field

#### Scenario: Refresh token includes jti
- **WHEN** `create_refresh_token(user)` is called
- **THEN** the resulting JWT payload contains a unique `jti` field

### Requirement: Refresh token verification checks blacklist
`verify_refresh_token` SHALL, after successful JWT decoding, query the `TokenBlacklist` table for the token's `jti`. If a matching entry exists with `expires_at > now()`, the system SHALL raise `ValueError("Token has been revoked")`.

#### Scenario: Revoked refresh token is rejected
- **WHEN** `verify_refresh_token` is called with a token whose `jti` exists in the blacklist
- **THEN** `ValueError("Token has been revoked")` is raised

#### Scenario: Non-revoked refresh token is accepted
- **WHEN** `verify_refresh_token` is called with a token whose `jti` is not in the blacklist
- **THEN** the `User` object is returned

#### Scenario: Expired blacklist entry is ignored
- **WHEN** `verify_refresh_token` is called with a token whose `jti` exists in the blacklist but `expires_at` has passed
- **THEN** the blacklist entry is treated as expired and the `User` object is returned

## MODIFIED Requirements

### Requirement: AuthService handles login and token issuance
The system SHALL define an `AuthService(@dataclass, session: AsyncSession)` with `_dao: UserDAO` in `__post_init__`. Methods: `authenticate(email, password) -> User`, `create_access_token(user) -> str`, `create_refresh_token(user) -> str`, `verify_access_token(token) -> User`, `verify_refresh_token(token) -> User`.

`authenticate` SHALL raise `ValueError` if email not found or password is incorrect.

`create_access_token` SHALL issue a JWT with `sub=user.id`, `role=user.role`, `jti` (a unique UUID4), expiry of 15 minutes, signed with `settings.auth.secret_key` using `jwt.encode()` from `PyJWT`.

`create_refresh_token` SHALL issue a JWT with `sub=user.id`, `jti` (a unique UUID4), expiry of 7 days, using `jwt.encode()`.

`verify_access_token` SHALL call `jwt.decode()` and raise `ValueError` if token is expired or invalid.

`verify_refresh_token` SHALL call `jwt.decode()`, check the token blacklist, and raise `ValueError` if token is expired, invalid, or revoked.

#### Scenario: Successful login
- **WHEN** `authenticate("admin@example.com", "correct_password")` is called
- **THEN** the `User` object is returned

#### Scenario: Wrong password raises ValueError
- **WHEN** `authenticate("admin@example.com", "wrong")` is called
- **THEN** `ValueError` is raised

#### Scenario: Expired token rejected
- **WHEN** `verify_access_token` is called with a token past its expiry
- **THEN** `ValueError` is raised

#### Scenario: Revoked refresh token rejected
- **WHEN** `verify_refresh_token` is called with a token whose JTI has been blacklisted
- **THEN** `ValueError` is raised

### Requirement: Login endpoint issues access and refresh tokens
The system SHALL expose `POST /auth/login` accepting `{email: str, password: str}`. On success it SHALL return `{access_token: str, token_type: "bearer"}` in the body and set a `refresh_token` `HttpOnly` cookie (7-day expiry, `SameSite=lax`, `secure` flag controlled by `settings.auth.cookie_secure`). On failure it SHALL return HTTP 401.

#### Scenario: Login with secure cookie disabled
- **WHEN** `settings.auth.cookie_secure` is `False` and login succeeds
- **THEN** the `refresh_token` cookie is set without the `secure` flag

#### Scenario: Login with secure cookie enabled
- **WHEN** `settings.auth.cookie_secure` is `True` and login succeeds
- **THEN** the `refresh_token` cookie is set with `secure=True`

### Requirement: Logout endpoint clears the refresh token cookie and revokes the token
The system SHALL expose `POST /auth/logout`. It SHALL extract the `jti` and `exp` from the `refresh_token` cookie (decoding without full verification), insert the `jti` into the `TokenBlacklist` table, delete the `refresh_token` cookie, and return HTTP 204. If the `refresh_token` cookie is absent, it SHALL still return HTTP 204.

#### Scenario: Logout blacklists the refresh token
- **WHEN** `POST /auth/logout` is called with a valid `refresh_token` cookie
- **THEN** the token's `jti` is inserted into `TokenBlacklist`, the cookie is deleted, and HTTP 204 is returned

#### Scenario: Logout without cookie succeeds
- **WHEN** `POST /auth/logout` is called without a `refresh_token` cookie
- **THEN** HTTP 204 is returned without error

#### Scenario: Revoked token cannot refresh
- **WHEN** `POST /auth/refresh` is called after `POST /auth/logout`
- **THEN** HTTP 401 is returned because the refresh token is in the blacklist

### Requirement: Staff-level dependency accepts admin and staff roles
The system SHALL define a `require_staff` FastAPI dependency in `booking_agent.api.deps` that chains `get_current_user` and checks `user.role in (UserRole.ADMIN, UserRole.STAFF)`. If the role is neither, it SHALL raise `HTTPException(403, "Staff access required")`. This dependency is used on routes accessible to all internal users (appointments, customers, smart booking, chat staff ops, notifications).

#### Scenario: Admin user passes staff check
- **WHEN** a request with an `admin` role token is made to a `require_staff`-protected route
- **THEN** the route handler receives the `User` object and processes the request

#### Scenario: Staff user passes staff check
- **WHEN** a request with a `staff` role token is made to a `require_staff`-protected route
- **THEN** the route handler receives the `User` object and processes the request

#### Scenario: Unauthenticated request rejected
- **WHEN** a request with no token is made to a `require_staff`-protected route
- **THEN** HTTP 401 is returned

### Requirement: User management endpoints (admin only)
The system SHALL expose REST endpoints under `/admin/users` protected by `require_admin`:

- `GET /admin/users` — list all user accounts; returns `list[UserOut]`
- `POST /admin/users` — create a user with `{email: str, password: str, role: UserRole, employee_id: str | None}`; returns `UserOut` with HTTP 201; returns HTTP 409 if email already exists
- `PATCH /admin/users/{id}` — update `email`, `role`, or `employee_id`; returns `UserOut`; HTTP 404 if not found
- `DELETE /admin/users/{id}` — deactivate the user (`is_active=False`); HTTP 204; HTTP 400 if attempting to deactivate self; HTTP 404 if not found

`UserOut` SHALL include `employee_name: str | None` — the resolved name of the linked employee — alongside `employee_id`. When `employee_id` is set, `employee_name` is populated via a LEFT JOIN to the `employees` table. When `employee_id` is `None`, `employee_name` is `None`.

#### Scenario: Create staff user linked to employee
- **WHEN** `POST /admin/users` is called with `{email, password, role: "staff", employee_id: "<valid_id>"}`
- **THEN** HTTP 201 is returned with the new `UserOut` including `employee_id` and the resolved `employee_name`

#### Scenario: List users includes resolved employee name
- **WHEN** `GET /admin/users` is called and a user has `employee_id` set
- **THEN** the response includes `employee_name` with the employee's name for that user

#### Scenario: Unlinked user has null employee_name
- **WHEN** `GET /admin/users` is called and a user has `employee_id = None`
- **THEN** `employee_name` is `null` for that user

#### Scenario: Duplicate email returns 409
- **WHEN** `POST /admin/users` is called with an email that already exists
- **THEN** HTTP 409 is returned

#### Scenario: Admin cannot deactivate themselves
- **WHEN** `DELETE /admin/users/{id}` is called where `id` matches the calling admin's own user ID
- **THEN** HTTP 400 is returned

#### Scenario: Staff cannot access user management
- **WHEN** a `staff` role token is used on any `/admin/users` route
- **THEN** HTTP 403 is returned

### Requirement: Admin can reset any user's password with forced change on next login
The system SHALL expose `POST /admin/users/{id}/reset-password` protected by `require_admin`, accepting `{new_password: str}`. It SHALL hash `new_password` via `hash_password()`, update the user's password hash, and set `must_change_password = True` on the user record. It SHALL return HTTP 204. If the user is not found, it SHALL return HTTP 404.

#### Scenario: Admin resets staff password
- **WHEN** `POST /admin/users/{id}/reset-password` is called with a valid `id` and `new_password`
- **THEN** HTTP 204 is returned, `must_change_password` is set to `True`, and the user can subsequently log in with `new_password`

#### Scenario: Reset sets must_change_password flag
- **WHEN** `POST /admin/users/{id}/reset-password` is called
- **THEN** the user record has `must_change_password = True` after the call

#### Scenario: Unknown user returns 404
- **WHEN** `POST /admin/users/{id}/reset-password` is called with an unknown `id`
- **THEN** HTTP 404 is returned

### Requirement: Authenticated user can change their own password
The system SHALL expose `POST /auth/change-password` protected by `get_current_user`, accepting `{current_password: str, new_password: str}`. It SHALL verify `current_password` against the user's stored hash via `verify_password()`. On success it SHALL hash `new_password`, update the record, set `must_change_password = False`, and return HTTP 204. On incorrect `current_password` it SHALL return HTTP 400.

#### Scenario: Correct current password accepted
- **WHEN** `POST /auth/change-password` is called with the correct `current_password` and a new `new_password`
- **THEN** HTTP 204 is returned, `must_change_password` is set to `False`, and subsequent logins with `new_password` succeed

#### Scenario: Wrong current password rejected
- **WHEN** `POST /auth/change-password` is called with an incorrect `current_password`
- **THEN** HTTP 400 is returned and the password is unchanged

#### Scenario: Change password clears must_change_password flag
- **WHEN** a user with `must_change_password = True` successfully calls `POST /auth/change-password`
- **THEN** `must_change_password` is set to `False` on their record

### Requirement: User model includes must_change_password flag
The `User` domain model and `users` ORM table SHALL include a `must_change_password: bool` field defaulting to `False`. It is set to `True` by `POST /admin/users/{id}/reset-password` and cleared to `False` by a successful `POST /auth/change-password`.

#### Scenario: New user has must_change_password False by default
- **WHEN** a new user is created via `POST /admin/users`
- **THEN** `must_change_password` is `False` on the created record

### Requirement: Login response includes must_change_password flag
`POST /auth/login` SHALL include `"must_change_password": bool` in the JSON response body alongside `access_token`. When `True`, the frontend SHALL redirect the user to the Change Password page immediately after login, before allowing navigation to any other route. `must_change_password` SHALL NOT be encoded in the JWT.

#### Scenario: Login with must_change_password True signals frontend
- **WHEN** a user whose `must_change_password = True` logs in
- **THEN** the login response body contains `"must_change_password": true`

#### Scenario: Normal login does not require password change
- **WHEN** a user whose `must_change_password = False` logs in
- **THEN** the login response body contains `"must_change_password": false` and the user proceeds to the dashboard

### Requirement: Appointment visibility is scoped by role and feature flag
When `GET /appointments` is called by a `staff` role user and `settings.auth.staff_see_all_appointments` is `False`, the system SHALL filter results to appointments where `employee_id = current_user.employee_id`. When the flag is `True` (default), staff see all appointments regardless of `employee_id`. Admin users always see all appointments.

#### Scenario: Staff with flag True sees all appointments
- **WHEN** a `staff` user calls `GET /appointments` and `staff_see_all_appointments = True`
- **THEN** all appointments are returned regardless of `employee_id`

#### Scenario: Staff with flag False sees only their appointments
- **WHEN** a `staff` user calls `GET /appointments` and `staff_see_all_appointments = False`
- **THEN** only appointments where `employee_id` matches `current_user.employee_id` are returned

#### Scenario: Admin always sees all appointments
- **WHEN** an `admin` user calls `GET /appointments` regardless of the flag value
- **THEN** all appointments are returned

### Requirement: Protected routes require a valid Bearer token with query-parameter fallback
The system SHALL define a `get_current_user` FastAPI dependency in `booking_agent.api.deps` that reads the `Authorization: Bearer <token>` header, calls `AuthService.verify_access_token()`, and returns the `User`. If the `Authorization` header is absent or invalid, it SHALL fall back to reading the token from the `?token=` query parameter. If both sources are missing or invalid, it SHALL raise `HTTPException(401)`. Routes use one of three dependency tiers: `get_current_user` (any valid token), `require_staff` (`admin` or `staff` role), or `require_admin` (`admin` role only).

#### Scenario: Valid Bearer token grants access
- **WHEN** a request includes a valid non-expired Bearer token
- **THEN** the route handler receives the `User` object and processes the request

#### Scenario: Missing token rejected
- **WHEN** a request to a protected route has no Authorization header and no `?token=` query parameter
- **THEN** HTTP 401 is returned

#### Scenario: Query parameter token used as fallback
- **WHEN** a request has no Authorization header but includes a valid `?token=<value>` query parameter
- **THEN** the route handler receives the `User` object and processes the request

#### Scenario: Invalid query parameter token rejected
- **WHEN** a request has no Authorization header and the `?token=` query parameter contains an expired or malformed token
- **THEN** HTTP 401 is returned

#### Scenario: Header takes precedence over query parameter
- **WHEN** a request includes both a valid Authorization header and a `?token=` query parameter
- **THEN** the header token is used and the query parameter is ignored

#### Scenario: Staff cannot access admin-only routes
- **WHEN** a `staff` role user's token is used on an `admin`-only route
- **THEN** HTTP 403 is returned
