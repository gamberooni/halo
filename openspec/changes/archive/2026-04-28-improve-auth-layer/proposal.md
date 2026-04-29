## Why

The current auth implementation has a critical frontend bug: expired access tokens trigger a redirect to `/admin/login` instead of silently refreshing via `POST /auth/refresh`. This means admin users are forcibly logged out every 15 minutes despite having valid refresh tokens. Additionally, the SSE notifications endpoint is non-functional because `EventSource` can't send the `Authorization` header — the token is sent via query param but the backend only reads from headers. There is no rate limiting on login, and logout leaves refresh tokens cryptographically valid with no server-side revocation. Several routes that the `http-api` spec already requires to be authenticated are still open. These gaps are causing real user friction and security risk.

## What Changes

- Frontend axios interceptor calls `POST /auth/refresh` on 401 before redirecting to login, using a lock to coalesce concurrent refresh requests
- `get_current_user` dependency extended to accept token from `?token=` query parameter when no `Authorization` header is present (for SSE/EventSource)
- New `TokenBlacklist` table and revocation logic — `POST /auth/logout` stores refresh token JTI server-side; token verification checks blacklist
- `POST /auth/login` rate-limited to 5 attempts per minute per IP via `slowapi`
- CORS middleware added to `create_app()` (already required by `http-api` spec, not yet implemented)
- Refresh token cookie gains `secure` flag toggle via settings
- **BREAKING**: All admin CRUD routes (`/employees`, `/services`, `/appointments`, `/customers`, `/availability`, `/bookings/available`) gain `Depends(require_admin)`. These are already spec-required by `http-api` but were never enforced, so existing admin frontend usage will now authenticate correctly; unauthenticated access via tools like `curl` will be rejected

## Capabilities

### New Capabilities
- `api-rate-limiting`: Rate limiting on the `POST /auth/login` endpoint to prevent brute-force attacks. Includes integration of `slowapi` library, configurable limits, and standard 429 response format.
- `token-refresh-frontend`: Automatic silent refresh of access tokens in the frontend axios interceptor. When the access token expires, the interceptor calls `POST /auth/refresh` to obtain a new token and retries the original request before falling back to a login redirect.

### Modified Capabilities
- `user-auth`:
  - `get_current_user` dependency SHALL accept tokens from the `?token=` query parameter as a fallback when no `Authorization` header is present
  - Logout SHALL invalidate the refresh token server-side by storing its JTI in a token blacklist table
  - Refresh token cookie SHALL support a configurable `secure` flag

## Impact

- **Frontend**: `frontend/src/api/axios-instance.ts` — new refresh logic with concurrent-request coalescing
- **Backend deps**: `src/booking_agent/api/deps.py` — query-parameter token fallback in `get_current_user`
- **Backend auth service**: `src/booking_agent/domain/auth/service.py` — JTI in token payloads, blacklist checks
- **Backend auth routes**: `src/booking_agent/api/routes/auth.py` — rate limiting, `secure` cookie flag, blacklist insertion on logout
- **Backend ORM**: `src/booking_agent/infrastructure/orm.py` — new `TokenBlacklist` SQLAlchemy model
- **Backend app**: `src/booking_agent/api/app.py` — CORS middleware, slowapi middleware
- **Backend settings**: `src/booking_agent/settings.py` — new rate-limit, CORS origins, and cookie `secure` settings
- **All admin route files**: add router-level `Depends(require_admin)` to `employees.py`, `services.py`, `appointments.py`, `customers.py`, `availability.py`, `smart_booking.py`
- **New dependency**: `slowapi` (rate limiting library)
- **Database**: new Alembic migration for `token_blacklist` table
