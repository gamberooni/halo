## ADDED Requirements

### Requirement: Axios interceptor silently refreshes expired access tokens
The frontend axios instance SHALL intercept HTTP 401 responses and attempt to obtain a new access token by calling `POST /auth/refresh` before redirecting to the login page. On success, the interceptor SHALL retry the original failed request with the new token. On failure (refresh returns 401), the interceptor SHALL redirect the browser to `/admin/login`.

#### Scenario: Expired access token is silently refreshed
- **WHEN** an API request returns HTTP 401 and the client has a valid `refresh_token` cookie
- **THEN** the interceptor calls `POST /auth/refresh`, stores the new access token, and retries the original request

#### Scenario: Original request succeeds after token refresh
- **WHEN** the token refresh succeeds and the original request is retried
- **THEN** the retried request completes successfully and the caller receives the response

### Requirement: Concurrent 401 responses coalesce into a single refresh call
When multiple in-flight requests encounter HTTP 401 simultaneously, the interceptor SHALL ensure only one `POST /auth/refresh` call is made. Subsequent 401 handlers SHALL await the in-progress refresh promise and use the resulting token to retry their own requests.

#### Scenario: Multiple concurrent 401s trigger one refresh
- **WHEN** 3 API requests are in-flight and all return 401 simultaneously
- **THEN** exactly one `POST /auth/refresh` call is made and all 3 original requests are retried with the new token

### Requirement: Failed refresh triggers login redirect
If `POST /auth/refresh` returns HTTP 401 (refresh token expired or invalid), the interceptor SHALL clear the stored access token from both `localStorage` and `window.__auth_token__`, then redirect the browser to `/admin/login`.

#### Scenario: Expired refresh token redirects to login
- **WHEN** `POST /auth/refresh` returns HTTP 401
- **THEN** the access token is cleared and the browser is redirected to `/admin/login`

#### Scenario: Refresh not attempted if already on login page
- **WHEN** a 401 occurs and the current page is already `/admin/login`
- **THEN** no refresh attempt is made and no redirect occurs

### Requirement: Retried request fails with another 401 triggers immediate redirect
If the retried original request (with the freshly-obtained access token) returns HTTP 401 again, the interceptor SHALL redirect to `/admin/login` without attempting another refresh, to prevent infinite refresh loops.

#### Scenario: Double 401 after refresh redirects to login
- **WHEN** a request returns 401, is refreshed successfully, and the retry also returns 401
- **THEN** the browser is redirected to `/admin/login` without a second refresh attempt
