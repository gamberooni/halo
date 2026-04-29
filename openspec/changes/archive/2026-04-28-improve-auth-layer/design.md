## Context

The booking-agent admin SPA uses a stateless JWT auth scheme: a short-lived access token (15 min, in `localStorage`) and a long-lived refresh token (7 days, in an `HttpOnly` cookie). The `http-api` spec already requires all booking API routes to authenticate via `require_admin`, but most route files never added the dependency. The SSE notifications endpoint is currently non-functional because `EventSource` lacks custom header support. There is no rate limiting or server-side token revocation.

## Goals / Non-Goals

**Goals:**
- Eliminate the forced logout every 15 minutes by adding silent token refresh in the frontend
- Fix the SSE notifications endpoint by making `get_current_user` compatible with query-parameter tokens
- Enforce admin authentication on all admin CRUD routes (already spec-required in `http-api`)
- Add server-side refresh token revocation so logout truly invalidates the refresh token
- Rate-limit `POST /auth/login` (by `ip:email`) and `POST /auth/refresh` (by IP) to deter brute-force and abuse
- Add CORS middleware (already spec-required in `http-api`)
- Support multiple admin and staff users with a two-tier role model (`admin` vs `staff`)
- Provide a user management API (create/update/deactivate user accounts, link to employee records)
- Provide password management: self-service change-password and admin-initiated reset
- Add a business-level feature flag controlling whether staff see all appointments or only their own

**Non-Goals:**
- Password complexity requirements or account lockout — deferred to a future change
- Asymmetric key support (RS256) — staying with HS256 for simplicity
- Adding auth to customer-facing public endpoints (`GET /bookings/available`, `POST /chat/conversations`, `GET /chat/conversations/*/messages`, WebSocket chat) — these remain public by design
- A separate staff-facing SPA — role-based conditional rendering in the existing admin SPA is sufficient

## Decisions

### 1. Frontend token refresh: promise-based coalescing lock

**Choice:** Use a module-level promise lock in `axios-instance.ts`. When any request gets a 401, the interceptor checks for an existing refresh promise. If one exists, it awaits it; if not, it starts one by calling `POST /auth/refresh`. On success, the new access token is written to `localStorage` and `window.__auth_token__`, and all queued requests are retried with the new token. On failure, the lock is cleared and a redirect to `/admin/login` is triggered.

**Rationale:** Without coalescing, N concurrent requests on token expiry would fire N parallel `POST /auth/refresh` calls, each issuing a new access token. The lock ensures exactly one refresh call.

**Alternatives considered:**
- `axios-auth-refresh` library — adds a dependency for ~20 lines of logic; our custom lock is simpler and more transparent.
- Interceptor that checks token expiry proactively (before the request) — requires decoding the JWT client-side to read `exp`. This adds complexity and clock-skew sensitivity. Reactive 401 handling is standard practice.

### 2. SSE auth: extend `get_current_user` with query-parameter fallback

**Choice:** Modify `get_current_user` in `api/deps.py` to accept tokens from the `?token=` query parameter as a fallback when no `Authorization` header is present. Use `HTTPBearer(auto_error=False)` so a missing header does not raise, then check `request.query_params.get("token")`.

**Rationale:** `EventSource` does not support custom HTTP headers. The frontend already sends the token as `?token=<value>` in `useSSE.ts`. This is the minimal backend change to make it work.

**Alternatives considered:**
- Separate `get_current_user_sse` dependency — avoids modifying the existing dependency but duplicates token validation logic. Rejected: increases maintenance burden for little benefit.
- Use the `refresh_token` cookie for SSE auth — would work since cookies are sent automatically, but requires a new `verify_refresh_token` path in the SSE dependency. More complex than the query-param approach. Rejected in favor of simplicity.

### 3. Token revocation: JTI-based blacklist table

**Choice:** Add a `uuid7` or `uuid4` `jti` (JWT ID) claim to both access and refresh tokens at creation time. Create a `TokenBlacklist` SQLAlchemy model with columns `jti: str (PK)`, `expires_at: datetime (indexed)`. On `POST /auth/logout`, extract the `jti` and `exp` from the refresh token cookie (decode without full verification), insert into the blacklist. During `verify_refresh_token`, check if the token's `jti` exists in the blacklist. Blacklist entries are not proactively purged — the verification query filters `expires_at > now()` so expired entries are naturally ignored.

**Rationale:** Without server-side revocation, a stolen refresh token is valid for up to 7 days after logout, and there is no way to invalidate it. The blacklist approach adds one DB read per refresh-token verification, which is acceptable since refresh is an infrequent operation (~1 per 15 minutes per user).

**Alternatives considered:**
- Blacklist access tokens too — adds a DB query to every single API request, unacceptable performance impact. Access tokens are only 15-minute windows; the risk of a stolen access token is bounded by that short lifetime.
- Token versioning (increment a `token_version` on the `User` row on logout) — simpler than a blacklist table but only supports "invalidate all tokens for this user", not per-token revocation. The blacklist approach is more precise.
- Redis-based blacklist with TTL — requires Redis as a new infrastructure dependency. Postgres is already available and sufficient for this workload.

### 4. Rate limiting: slowapi with in-memory backend, composite ip:email key for login

**Choice:** Add `slowapi` as a dependency. Use the in-memory backend — no Redis required. Add `SlowAPIMiddleware` to `create_app()`.

Apply two rate limits:
- `POST /auth/login` — 5/minute keyed by `ip:email` composite. The key function reads the request body's `email` field (already parsed by FastAPI/Pydantic) from `request.state` and concatenates with `request.client.host`. Falls back to IP-only if email cannot be read (e.g., malformed request body before Pydantic validation).
- `POST /auth/refresh` — 30/minute keyed by IP only (no credential to scope by; rate is permissive since legitimate use is ~1 call per 15 minutes per user).

**Rationale:** A pure IP key for login would rate-limit legitimate staff on a shared office network when one colleague makes repeated attempts. Scoping by `ip:email` means the limit applies to a specific credential being attacked, not the network location. `30/minute` for refresh is high enough that no legitimate user will ever hit it but blocks automated token cycling from a stolen cookie.

**`ip:email` key implementation detail:** `slowapi` key functions receive the `Request` object synchronously. FastAPI caches the request body after Pydantic parsing, so reading `await request.json()` inside an `async` key function is safe. The limiter is initialised with `key_func=login_rate_key` where `login_rate_key` is an `async` function — `slowapi` ≥ 0.1.9 supports async key functions.

**Alternatives considered:**
- Pure IP key — risks blocking shared-office users. Rejected in favour of composite key.
- `ip:email` for refresh too — refresh carries no credential in the body, so IP-only is the natural scope.
- Manual rate limiting with a DB counter — more code, DB load on every login attempt. Rejected.
- Redis-backed slowapi — requires Redis. Deferred: can switch if horizontal scaling is needed.

### 5. CORS: configurable origins with credential support

**Choice:** Add `CORSMiddleware` to `create_app()` with `allow_credentials=True`, origins sourced from `settings.auth.cors_origins: list[str]` (default `["http://localhost:3000"]`). Methods and headers stay open (`["*"]`).

**Rationale:** Credential support is required because the `refresh_token` cookie is sent with `credentials: "include"` semantics. Origins must be explicitly listed (wildcard `*` is incompatible with `allow_credentials=True` per the CORS spec).

**Alternatives considered:**
- No CORS middleware — the SPA and API are served from the same origin in production (single `create_app` serving both), so CORS is not strictly needed. However, the `http-api` spec already requires it, and it's a defense-in-depth measure for any scenario where the frontend is deployed separately.

### 6. Router-level auth enforcement: two-tier split

**Choice:** Add router-level dependencies using `APIRouter(dependencies=[Depends(...)])`. Split into two tiers:

| Router | Dependency | Reasoning |
|---|---|---|
| `employees.py` | `require_admin` | Hiring/firing is manager-only |
| `services.py` | `require_admin` | Service catalog config is manager-only |
| `availability.py` | `require_admin` | Business hours config is manager-only |
| `appointments.py` | `require_staff` | Front desk needs full appointment access |
| `customers.py` | `require_staff` | Front desk needs customer management |
| `smart_booking.py` | `require_staff` | Staff needs to check available slots |
| `chat.py` (staff ops) | `require_staff` per-route | Staff handles HITL chat |
| `notifications.py` | `require_staff` | Staff needs escalation alerts |

`require_staff` accepts both `admin` and `staff` roles. `require_admin` accepts only `admin`.

**Routers NOT protected (public by design):**
- `auth.py` — login/refresh/logout/change-password are auth endpoints
- Most of `chat.py` — conversation creation, messaging, and history are customer-facing
- `ws/chat.py` — customer-facing WebSocket

**Rationale:** Not every employee needs manager-level access. Separating the two tiers lets front-desk staff operate appointments and customers without being able to reconfigure the business's service menu or employee roster.

### 7. User management API: decoupled employee/credential model

**Choice:** Employee records and user accounts are managed independently. An admin creates a `User` (staff or admin role) via `POST /admin/users`, optionally linking it to an existing employee via `employee_id`. There is no automatic credential provisioning when an employee is created.

A new `admin` sub-router in `api/routes/admin_users.py` exposes:
- `GET /admin/users` — list all user accounts
- `POST /admin/users` — create a user with `{email, password, role, employee_id?}`
- `PATCH /admin/users/{id}` — update email, role, or employee link
- `DELETE /admin/users/{id}` — deactivate (soft delete, `is_active=False`); cannot deactivate self
- `POST /admin/users/{id}/reset-password` — admin sets a new password without requiring the current one

All routes under `/admin/users` use `require_admin`.

**Rationale:** Not all employees need dashboard logins (e.g., a therapist who never uses the admin panel). Decoupling avoids orphaned credentials and keeps employee management and user management as separate concerns. The explicit link via `employee_id` supports the appointment visibility flag.

**Alternatives considered:**
- Auto-provision credentials on employee creation — forces a login on every employee, even those who don't need one. Rejected.

### 8. Password management: self-service + admin reset with forced change on reset

**Choice:**
- `POST /auth/change-password` — authenticated endpoint, accepts `{current_password: str, new_password: str}`. Verifies `current_password` with bcrypt before hashing and storing `new_password`. Returns HTTP 204. Clears `must_change_password` flag.
- `POST /admin/users/{id}/reset-password` — admin-only, accepts `{new_password: str}`. No current password required. Sets `must_change_password = True` on the user record. Returns HTTP 204.

When a user with `must_change_password = True` logs in, the login response SHALL include `"must_change_password": true` alongside the access token. The frontend SHALL detect this and redirect the user to the Change Password page before allowing access to any other route. Once the user successfully completes `POST /auth/change-password`, `must_change_password` is set to `False` and normal navigation resumes.

The `must_change_password` flag is **not** encoded in the JWT. It is checked at login time and communicated via the login response body. The access token itself is valid for all routes — enforcement is a frontend concern, keeping the backend stateless.

**Rationale:** Forcing a password change on first login after an admin reset is a standard security practice. It ensures the admin-set password (potentially shared over Slack or email) is not the permanent credential. Implementing enforcement on the frontend (rather than blocking every API call server-side) avoids the complexity of adding a middleware check to every protected route, while the security goal — ensuring the temporary password is changed — is achieved for well-behaved clients (the admin SPA). Server-side enforcement of `must_change_password` on every request would add a DB read to every API call; deferred to a future hardening pass if required.

**Alternatives considered:**
- Encode `must_change_password` in the JWT and reject all requests server-side — adds DB read on every protected request to verify the flag hasn't changed since the token was issued. Rejected for performance.
- Short-lived token on reset that only grants access to `/auth/change-password` — cleaner server-side enforcement but significantly more complex token lifecycle. Deferred.

### 9. Appointment visibility flag

**Choice:** Add `staff_see_all_appointments: bool = True` to `AuthSettings`. In `GET /appointments`, after resolving `current_user` via `require_staff`, add a conditional filter:

```python
if current_user.role == UserRole.STAFF and not settings.auth.staff_see_all_appointments:
    filters.append(AppointmentRow.employee_id == current_user.employee_id)
```

Default `True` means staff see all appointments out of the box — operators opt in to restriction by setting `BOOKING_AGENT__AUTH__STAFF_SEE_ALL_APPOINTMENTS=false`.

**Rationale:** Different businesses have different privacy norms. A small spa may want front-desk staff to see the full schedule; a larger operation may want stylists to only see their own column. The flag makes this a configuration decision, not a code change.

### 10. Role-aware SPA: single admin SPA with conditional rendering

**Choice:** Keep the single admin SPA. Extend `AuthContext` to store `user: UserOut | null` (populated from the login response, which already returns user info). Add a `RequireRole` component:

```tsx
function RequireRole({ role, children }: { role: UserRole; children: ReactNode }) {
  const { user } = useAuth();
  if (!user || user.role !== role) return null;
  return <>{children}</>;
}
```

Admin-only nav items (Employees, Services, Availability, User Management) are wrapped in `<RequireRole role="admin">`. Staff see only Appointments, Customers, and Chat.

**Rationale:** Content overlap between roles is high — duplicating pages across two SPAs adds maintenance burden with no security benefit. The backend is the true enforcement layer; role-gating in the UI is purely UX polish to avoid staff encountering 403 errors on visible controls.

## Risks / Trade-offs

- **Risk: Query-param tokens logged in server access logs** → Mitigation: Document that production deployments should exclude the `token` query param from access logs. This is a known trade-off of SSE-over-HTTP and applies to any SSE auth approach.
- **Risk: In-memory rate limiter state lost on restart** → Mitigation: Acceptable for a single-process app. If multi-process deployment is needed, switch slowapi to Redis backend. The worst case is a brief window of no rate limiting after restart.
- **Risk: Token blacklist table grows unbounded** → Mitigation: Verification queries filter `expires_at > now()`, so expired entries are invisible to the application. A periodic cleanup (e.g., daily cron) can be added later if needed; for now, the 7-day maximum entry lifetime keeps growth bounded.
- **Risk: Refreshing the page during a refresh call could leave window.__auth_token__ stale** → Mitigation: `AuthProvider` initializes from `localStorage` on mount, not from `window.__auth_token__`. The axios instance reads from `window.__auth_token__` for performance, but the source of truth is `localStorage`.
- **Risk: Router-level `require_admin` breaks unauthenticated admin frontend usage** → Mitigation: The admin SPA already includes `ProtectedRoute` wrappers and sets the Bearer token on all requests. Authenticated admin users will see no change. The only impact is on unauthenticated access (curl, direct browser), which is the intended security improvement.
- **Risk: `ip:email` key function reads body after Pydantic validation** → Mitigation: FastAPI caches the raw body; `await request.json()` is safe to call in the async key function even after Pydantic has already consumed the body. If body parsing fails before the key function runs, the limiter falls back to IP-only — preventing a bypass via malformed JSON.
- **Risk: Staff with no linked `employee_id` under visibility flag `False`** → Resolved: the Employee list page shows a "Linked" badge (computed via `linked: bool` on `EmployeeOut`) making unlinked employees immediately visible to the admin. An unlinked staff user under the flag will see zero appointments — the indicator prompts the admin to complete the linkage.
- **Risk: `must_change_password` is frontend-enforced only** → Mitigation: A sufficiently motivated user could call the API directly while `must_change_password = True`. This is acceptable for the current threat model (internal staff tool). Full server-side enforcement can be added later if needed.

## Open Questions

- Should refresh token rotation also apply when the admin resets a user's password? (Current plan: password reset does not invalidate existing tokens — the user's next login will issue fresh tokens anyway.)
