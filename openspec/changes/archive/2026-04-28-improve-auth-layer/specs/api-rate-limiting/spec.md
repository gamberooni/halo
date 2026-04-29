## ADDED Requirements

### Requirement: Login endpoint is rate-limited by ip:email composite key
The system SHALL limit `POST /auth/login` to 5 requests per minute keyed by the composite `{client_ip}:{email}` string. This scopes the limit to the specific credential being attempted from a given IP, preventing false positives for legitimate users on a shared network. When the limit is exceeded, the system SHALL return HTTP 429 with a `Retry-After` header and a JSON body containing `{ detail: "Too many login attempts" }`. If the email field cannot be parsed from the request body, the limiter SHALL fall back to IP-only as the key.

#### Scenario: Normal login succeeds
- **WHEN** a client makes fewer than 5 login requests within a minute for a given email
- **THEN** the request is processed normally and returns the appropriate response

#### Scenario: Rate limit exceeded returns 429
- **WHEN** a client makes 5 login requests within one minute for the same IP and email combination, and attempts a 6th
- **THEN** the system returns HTTP 429 with a `Retry-After` header

#### Scenario: Different email from same IP is not blocked
- **WHEN** one user has exhausted their login rate limit and a different user on the same IP attempts to log in
- **THEN** the second user's request is processed normally

#### Scenario: Rate limit resets after window
- **WHEN** 60 seconds have elapsed since the first request in a window
- **THEN** the rate limiter resets and new requests are accepted

### Requirement: Rate limiter uses in-memory storage
The system SHALL use `slowapi` with an in-memory backend for rate limit tracking. The login limiter SHALL use an async `ip:email` composite key function. The refresh limiter SHALL use `get_remote_address` (IP only). Both limiters MAY share the same `Limiter` instance.

#### Scenario: Rate limiter survives configuration reload
- **WHEN** the rate limiter is initialized via `slowapi.Limiter`
- **THEN** it uses the default in-memory storage and requires no external infrastructure

### Requirement: Rate limiter is integrated into the FastAPI application
The `create_app()` factory SHALL add the `slowapi.middleware.SlowAPIMiddleware` to the application and expose `app.state.limiter` for use in route decorators. The login rate limit SHALL be applied via `@limiter.limit(settings.auth.login_rate_limit, key_func=login_rate_key)` on the login route handler. The refresh rate limit SHALL be applied via `@limiter.limit(settings.auth.refresh_rate_limit)` on the refresh route handler.

#### Scenario: Middleware registered on app creation
- **WHEN** `create_app()` is called
- **THEN** the `SlowAPIMiddleware` is added to the FastAPI application

### Requirement: Refresh endpoint is rate-limited by IP
The system SHALL limit `POST /auth/refresh` to 30 requests per minute per client IP address. When the limit is exceeded, the system SHALL return HTTP 429. The limit is more permissive than login (30 vs 5) because the refresh endpoint requires possession of a valid `HttpOnly` cookie, raising the bar for abuse.

#### Scenario: Normal refresh succeeds
- **WHEN** a client makes fewer than 30 refresh requests within a minute
- **THEN** the request is processed normally

#### Scenario: Refresh rate limit exceeded returns 429
- **WHEN** a client makes more than 30 refresh requests within one minute
- **THEN** HTTP 429 is returned

### Requirement: Rate limits are configurable
The rate limit values SHALL be configurable via `settings.auth.login_rate_limit` (default `"5/minute"`) and `settings.auth.refresh_rate_limit` (default `"30/minute"`). Changing either setting SHALL update the corresponding limit on the next application restart.

#### Scenario: Default login limit applied
- **WHEN** no custom login limit is set in environment variables
- **THEN** the system uses the default limit of 5 requests per minute

#### Scenario: Default refresh limit applied
- **WHEN** no custom refresh limit is set in environment variables
- **THEN** the system uses the default limit of 30 requests per minute
