## ADDED Requirements

### Requirement: User entity stores admin and staff accounts
The system SHALL define a `UserRole` string enum (`admin`, `staff`) and a `User` Pydantic `BaseModel` in `booking_agent.domain.auth.models` with fields: `id: str`, `email: str`, `password_hash: str`, `role: UserRole`, `employee_id: str | None`, `created_at: datetime`, `updated_at: datetime`. The model SHALL expose a `new(email, password_hash, role, employee_id)` classmethod and `to_orm()`.

### Requirement: Passwords are hashed with bcrypt
The system SHALL define `hash_password(plain: str) -> str` and `verify_password(plain: str, hashed: str) -> bool` functions in `booking_agent.domain.auth.service` using the `bcrypt` package directly (`bcrypt.hashpw` / `bcrypt.checkpw`). Plain-text passwords SHALL never be stored.

#### Scenario: Password verification
- **WHEN** a password is hashed and then verified with the correct plain text
- **THEN** `verify_password` returns `True`

#### Scenario: Wrong password rejected
- **WHEN** `verify_password` is called with incorrect plain text
- **THEN** it returns `False`

### Requirement: UserDAO persists user accounts
The system SHALL define a `UserDAO(@dataclass, session: AsyncSession)` with methods: `create(user) -> User`, `get_by_id(id) -> User | None`, `get_by_email(email) -> User | None`, `list_all() -> list[User]`, `update(user) -> User`, `delete(id) -> bool`.

### Requirement: AuthService handles login and token issuance
The system SHALL define an `AuthService(@dataclass, session: AsyncSession)` with `_dao: UserDAO` in `__post_init__`. Methods: `authenticate(email, password) -> User`, `create_access_token(user) -> str`, `create_refresh_token(user) -> str`, `verify_access_token(token) -> User`.

`authenticate` SHALL raise `ValueError` if email not found or password is incorrect.

`create_access_token` SHALL issue a JWT with `sub=user.id`, `role=user.role`, expiry of 15 minutes, signed with `settings.auth.secret_key` using `jwt.encode()` from `PyJWT`.

`create_refresh_token` SHALL issue a JWT with `sub=user.id`, expiry of 7 days, using `jwt.encode()`.

`verify_access_token` SHALL call `jwt.decode()` and raise `ValueError` if token is expired or invalid.

#### Scenario: Successful login
- **WHEN** `authenticate("admin@example.com", "correct_password")` is called
- **THEN** the `User` object is returned

#### Scenario: Wrong password raises ValueError
- **WHEN** `authenticate("admin@example.com", "wrong")` is called
- **THEN** `ValueError` is raised

#### Scenario: Expired token rejected
- **WHEN** `verify_access_token` is called with a token past its expiry
- **THEN** `ValueError` is raised

### Requirement: Login endpoint issues access and refresh tokens
The system SHALL expose `POST /auth/login` accepting `{email: str, password: str}`. On success it SHALL return `{access_token: str, token_type: "bearer", user: UserOut}` in the body and set a `refresh_token` `HttpOnly` cookie (7-day expiry, `SameSite=strict`). On failure it SHALL return HTTP 401.

### Requirement: Refresh endpoint issues a new access token
The system SHALL expose `POST /auth/refresh`. It SHALL read the `refresh_token` cookie, verify it, and return a new `{access_token: str, token_type: "bearer"}`. If the cookie is missing or invalid, it SHALL return HTTP 401.

### Requirement: Logout endpoint clears the refresh token cookie
The system SHALL expose `POST /auth/logout`. It SHALL delete the `refresh_token` cookie and return HTTP 204.

### Requirement: Protected routes require a valid Bearer token
The system SHALL define a `get_current_user` FastAPI dependency in `booking_agent.api.deps` that reads the `Authorization: Bearer <token>` header, calls `AuthService.verify_access_token()`, and returns the `User`. If the header is missing or invalid, it SHALL raise `HTTPException(401)`. Admin-only routes SHALL additionally check `user.role == UserRole.ADMIN` and raise `HTTPException(403)` if not.

#### Scenario: Valid token grants access
- **WHEN** a request includes a valid non-expired Bearer token
- **THEN** the route handler receives the `User` object and processes the request

#### Scenario: Missing token rejected
- **WHEN** a request to a protected route has no Authorization header
- **THEN** HTTP 401 is returned

#### Scenario: Staff cannot access admin-only routes
- **WHEN** a `staff` role user's token is used on an `admin`-only route
- **THEN** HTTP 403 is returned
