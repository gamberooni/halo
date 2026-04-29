## 1. Settings & Dependencies

- [x] 1.1 Add `slowapi` dependency to `pyproject.toml` and run `uv lock`
- [x] 1.2 Add `login_rate_limit: str = "5/minute"`, `refresh_rate_limit: str = "30/minute"`, `cookie_secure: bool = False`, `cors_origins: list[str] = ["http://localhost:3000"]`, and `staff_see_all_appointments: bool = True` to `AuthSettings` in `src/booking_agent/settings.py`

## 2. Database: Token Blacklist

- [x] 2.1 Add `TokenBlacklist` SQLAlchemy model to `src/booking_agent/infrastructure/orm.py` with columns `jti: str (PK)`, `expires_at: datetime (indexed)`
- [x] 2.2 Add `is_active: bool = True` and `must_change_password: bool = False` columns to `User` ORM model in `src/booking_agent/infrastructure/orm.py`
- [x] 2.3 Add `must_change_password: bool = False` field to `User` domain model in `src/booking_agent/domain/auth/models.py`
- [x] 2.4 Generate Alembic migration for `token_blacklist` table, `users.is_active`, and `users.must_change_password` columns via `uv run alembic revision --autogenerate -m "add_token_blacklist_user_is_active_must_change_password"`
- [x] 2.5 Verify migration applies cleanly: `uv run alembic upgrade head` and `uv run alembic downgrade -1`

## 3. Backend: Auth Service & DAO

- [x] 3.1 Add `uuid` import and `jti=str(uuid.uuid4())` claim to `create_access_token` payload in `src/booking_agent/domain/auth/service.py`
- [x] 3.2 Add `jti=str(uuid.uuid4())` claim to `create_refresh_token` payload in `src/booking_agent/domain/auth/service.py`
- [x] 3.3 Add `blacklist_token(jti: str, expires_at: datetime) -> None` method to `AuthService` that inserts into `TokenBlacklist`
- [x] 3.4 Add blacklist check to `verify_refresh_token`: query `TokenBlacklist` by JTI with `expires_at > now()`, raise `ValueError("Token has been revoked")` if found
- [x] 3.5 Add `get_token_jti_exp(token: str) -> tuple[str, datetime] | None` helper to decode a token without full verification (extract `jti` and `exp` for blacklisting on logout)
- [x] 3.6 Add `change_password(user: User, current_password: str, new_password: str) -> None` to `AuthService`: verify current password, hash new password, set `must_change_password=False`, update via `UserDAO.update()`; raise `ValueError` if current password is wrong
- [x] 3.7 Add `reset_password(user_id: str, new_password: str) -> None` to `AuthService`: look up user, hash new password, set `must_change_password=True`, update via `UserDAO.update()`; raise `ValueError` if user not found
- [x] 3.8 Add `deactivate(user_id: str) -> None` and `create_user(email, password, role, employee_id) -> User` methods to `UserDAO`
- [x] 3.9 Update `UserDAO.list_all()` and `UserDAO.get_by_id()` to LEFT JOIN against `employees` table on `employee_id`, returning `employee_name: str | None` alongside each user record

## 4. Backend: API Routes & Dependencies

- [x] 4.1 Extend `get_current_user` in `src/booking_agent/api/deps.py` to accept token from `?token=` query parameter as fallback when no `Authorization` header is present (use `HTTPBearer(auto_error=False)`)
- [x] 4.2 Add `require_staff` dependency to `src/booking_agent/api/deps.py`: chains `get_current_user`, checks `role in (ADMIN, STAFF)`, raises `HTTPException(403)` otherwise
- [x] 4.3 Add async `login_rate_key(request: Request) -> str` function to `src/booking_agent/api/routes/auth.py` that returns `"{client_ip}:{email}"` (reads email from `await request.json()`, falls back to IP-only on parse error)
- [x] 4.4 Add `Limiter` initialisation and `SlowAPIMiddleware` to `src/booking_agent/api/app.py`; expose on `app.state.limiter`
- [x] 4.5 Add `CORSMiddleware` to `create_app()` with origins from `settings.auth.cors_origins`, `allow_credentials=True`
- [x] 4.6 Update `POST /auth/login` in `src/booking_agent/api/routes/auth.py`: add `@limiter.limit(settings.auth.login_rate_limit, key_func=login_rate_key)` decorator; add `secure=settings.auth.cookie_secure` to `set_cookie`
- [x] 4.7 Update `POST /auth/refresh` in `src/booking_agent/api/routes/auth.py`: add `@limiter.limit(settings.auth.refresh_rate_limit)` decorator
- [x] 4.8 Update `POST /auth/logout` in `src/booking_agent/api/routes/auth.py`: extract JTI via `get_token_jti_exp`, call `blacklist_token`, delete cookie
- [x] 4.9 Add `POST /auth/change-password` route: `Depends(get_current_user)`, body `{current_password, new_password}`, calls `auth_svc.change_password()`, returns 204; returns 400 on wrong current password
- [x] 4.10 Update `POST /auth/login` response model to include `must_change_password: bool` field alongside `access_token`; populate from the authenticated user's `must_change_password` value
- [x] 4.11 Create `src/booking_agent/api/routes/admin_users.py` with router `prefix="/admin/users"`, `dependencies=[Depends(require_admin)]`; implement `GET /`, `POST /`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/reset-password` (sets `must_change_password=True`)
- [x] 4.12 Register `admin_users.router` in `src/booking_agent/api/app.py`
- [x] 4.13 Add `Depends(require_admin)` router-level dependency to `src/booking_agent/api/routes/employees.py`
- [x] 4.14 Add `Depends(require_admin)` router-level dependency to `src/booking_agent/api/routes/services.py`
- [x] 4.15 Add `Depends(require_admin)` router-level dependency to `src/booking_agent/api/routes/availability.py`
- [x] 4.16 Add `Depends(require_staff)` router-level dependency to `src/booking_agent/api/routes/appointments.py`
- [x] 4.17 Add `Depends(require_staff)` router-level dependency to `src/booking_agent/api/routes/customers.py`
- [x] 4.18 Add `Depends(require_staff)` router-level dependency to `src/booking_agent/api/routes/smart_booking.py`
- [x] 4.19 Replace per-route `Depends(get_current_user)` with `Depends(require_staff)` in `src/booking_agent/api/routes/notifications.py` and all staff-op routes in `chat.py`
- [x] 4.20 Add `linked: bool` field to `EmployeeOut` response model in `src/booking_agent/api/models/employees.py`
- [x] 4.21 Update `EmployeeDAO.list_all()` and `EmployeeDAO.get_by_id()` to compute `linked` via a LEFT JOIN / correlated EXISTS subquery against `users` where `employee_id = employees.id` and `is_active = True`
- [x] 4.22 Add `employee_name: str | None` field to `UserOut` response model in `src/booking_agent/api/models/auth.py`; populate from the `UserDAO` join result

## 5. Backend: Appointment Visibility Flag

- [x] 5.1 In `GET /appointments` handler, after resolving `current_user` via `require_staff`, add conditional filter: if `current_user.role == STAFF` and `not settings.auth.staff_see_all_appointments`, scope query to `employee_id = current_user.employee_id`

## 6. Frontend: Token Auto-Refresh

- [x] 6.1 Add module-level `_refreshPromise: Promise<string> | null` and `_isRetry: boolean` state to `frontend/src/api/axios-instance.ts`
- [x] 6.2 Implement `refreshAccessToken()` function: calls `POST /auth/refresh`, stores new token in `localStorage` and `window.__auth_token__`, clears `_refreshPromise` on completion
- [x] 6.3 Replace the 401 response interceptor logic: on 401, skip if already on login page or `_isRetry` flag set; if already refreshing await `_refreshPromise`; otherwise start refresh, set `_isRetry=true`, retry original request with new token
- [x] 6.4 Add double-401 guard: if the retried request also gets 401, clear token, redirect to `/admin/login`

## 7. Frontend: Role-Aware UI

- [x] 7.1 Add `user: UserOut | null` alongside `token` in `AuthContext` (`frontend/src/lib/auth.tsx`); populate from login response JSON (includes `must_change_password`); persist to `localStorage`
- [x] 7.2 Add `RequireRole` component that returns `null` if `user.role` does not match the required role
- [x] 7.3 Wrap admin-only nav items (Employees, Services, Availability, User Management) in `<RequireRole role="admin">`
- [x] 7.4 In `ProtectedRoute`, after auth check, redirect to `/admin/change-password` if `user.must_change_password === true` and current path is not already `/admin/change-password`
- [x] 7.5 Add Change Password page at `/admin/change-password` accessible to all authenticated users; calls `POST /auth/change-password`; on success clears `must_change_password` in `AuthContext` and redirects to dashboard
- [x] 7.6 Add User Management page (`/admin/users`): list users showing email, role, `employee_name` (with "Linked" badge when set), `must_change_password` indicator, deactivate and reset-password actions — all guarded by `RequireRole role="admin"`
- [x] 7.7 Update Employee list page: show "Linked" badge on employee rows where `linked = true` in the API response

## 8. Testing

- [x] 8.1 Add test: `jti` claim present in both access and refresh tokens (`tests/test_auth_service.py`)
- [x] 8.2 Add test: `verify_refresh_token` rejects a blacklisted token (`tests/test_auth_service.py`)
- [x] 8.3 Add test: `verify_refresh_token` accepts a non-blacklisted token (`tests/test_auth_service.py`)
- [x] 8.4 Add test: `change_password` succeeds with correct current password and sets `must_change_password=False` (`tests/test_auth_service.py`)
- [x] 8.5 Add test: `change_password` raises `ValueError` with wrong current password (`tests/test_auth_service.py`)
- [x] 8.6 Add test: `POST /auth/logout` blacklists the refresh token; subsequent `POST /auth/refresh` returns 401 (`tests/integration/test_auth_api.py`)
- [x] 8.7 Add test: `POST /auth/login` returns 429 after exceeding rate limit (`tests/integration/test_auth_api.py`)
- [x] 8.8 Add test: `POST /auth/refresh` returns 429 after exceeding 30/minute (`tests/integration/test_auth_api.py`)
- [x] 8.9 Add test: `require_admin` routes (`/employees`, `/services`, `/availability`) return 401 without token, 403 with `staff` token, 200 with `admin` token (`tests/integration/test_auth_api.py`)
- [x] 8.10 Add test: `require_staff` routes (`/appointments`, `/customers`, `/bookings/available`) return 401 without token, 200 with `staff` token, 200 with `admin` token (`tests/integration/test_auth_api.py`)
- [x] 8.11 Add test: `require_staff` on notifications SSE returns 401 without token, 200 with valid token via `?token=` query param (`tests/integration/test_auth_api.py`)
- [x] 8.12 Add test: `POST /admin/users` creates staff user with `employee_id` link (admin only) (`tests/integration/test_auth_api.py`)
- [x] 8.13 Add test: `DELETE /admin/users/{id}` returns 400 when admin attempts to deactivate self (`tests/integration/test_auth_api.py`)
- [x] 8.14 Add test: `POST /admin/users/{id}/reset-password` succeeds as admin, sets `must_change_password=True`, returns 403 as staff (`tests/integration/test_auth_api.py`)
- [x] 8.15 Add test: login response includes `must_change_password: true` after admin reset, `false` for normal users (`tests/integration/test_auth_api.py`)
- [x] 8.16 Add test: `POST /auth/change-password` after reset clears `must_change_password` and new login returns `must_change_password: false` (`tests/integration/test_auth_api.py`)
- [x] 8.17 Add test: `GET /employees` returns `linked: true` for an employee with an active linked user, `linked: false` for one without (`tests/integration/test_employees_api.py`)
- [x] 8.18 Add test: `GET /employees` returns `linked: false` when the only linked user has `is_active = False` (`tests/integration/test_employees_api.py`)
- [x] 8.19 Add test: `GET /admin/users` returns `employee_name` when `employee_id` is set, `null` when not set (`tests/integration/test_auth_api.py`)
- [x] 8.20 Add test: `GET /appointments` for staff with `staff_see_all_appointments=False` returns only own appointments (`tests/integration/test_appointments_api.py`)
- [x] 8.21 Add test: `GET /appointments` for staff with `staff_see_all_appointments=True` returns all appointments (`tests/integration/test_appointments_api.py`)
- [x] 8.22 Run full test suite: `uv run pytest`
