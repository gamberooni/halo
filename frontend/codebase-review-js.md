# Codebase Review — `frontend` (React 19 + Vite + TypeScript)

**Date:** 2026-05-11
**Reviewed by:** OpenCode automated review
**Scope:** All non-generated TypeScript/TSX source files in `frontend/src/` (~50 source + ~28 test files)
**Excluded:** `src/api/generated/` (orval-generated, not hand-authored)

---

## Overall Grade: C+

| Category        | Grade |
|-----------------|-------|
| Correctness     | C     |
| Maintainability | C+    |
| Testing         | B     |
| Security        | D     |
| Performance     | B     |
| Documentation   | D     |
| Architecture    | C+    |

---

## Category Grades & Findings

---

### 1. Correctness — C

#### Critical

**[COR-1]** `src/lib/useRefreshAuth` missing effect dependencies — stale closure
`src/lib/auth.tsx:115-131`
`useRefreshAuth()` has `useEffect(() => { ... }, [])` (empty deps) but the effect body reads `token` and calls `setToken(token, user)`. If `token` ever changes (e.g., after a re-login), the effect will never re-run and `setToken` captures the original stale value.
_Severity: high · Effort: low_

**[COR-2]** JWT token passed as URL query parameter in SSE hook
`src/lib/useSSE.ts:20`
```ts
const es = new EventSource(`/api/admin/notifications?token=${token}`);
```
The token appears in browser history, server access logs, referrer headers, and proxy logs. This is a correctness issue as much as a security one — the design assumption that query-param tokens are "safe enough" is wrong.
_Severity: high · Effort: medium_

#### High

**[COR-3]** Widespread floating promises (~15+ instances)
Multiple files: `AppointmentsPage.tsx:181,192,296,382,395`, `LiveQueuePage.tsx:useEffect,onClose`, `TakeoverPanel.tsx:76`, `CustomersPage.tsx:multiple`, `OutletsPage.tsx:83,90`
Async functions (`fetchAppointments`, `fetchConversations`, `fetchMessages`, etc.) are called without `await` and without `.catch()`. While these are fire-and-forget refreshes, unhandled rejections are swallowed silently — users get no feedback when fetches fail mid-flow.
Pattern: `useEffect(() => { fetchXxx(); }, [])` and `setInterval(fetchXxx, N)`.
_Severity: medium · Effort: medium_

**[COR-4]** Silent empty `catch {}` blocks — 10+ instances
`src/pages/admin/customers/CustomersPage.tsx:261,271,304,371,596,697,832,875,1005`
`src/pages/admin/outlets/OutletsPage.tsx:124,134`
Errors are swallowed with no toast, no log, no state update. The comment `/* endpoint may not exist yet */` at line 261 is particularly concerning — it accepts partial API availability as normal in production code.
_Severity: medium · Effort: low_

#### Medium

**[COR-5]** Explicit `any` in catch blocks and event handlers
`src/pages/admin/availability/AvailabilityPage.tsx:129,455` — `err: any` then `err?.response?.data?.detail?.message`
`src/pages/admin/appointments/AppointmentsPage.tsx:457,461` — `extendedProps: any` for FullCalendar
TypeScript cannot help with these shapes. Use `unknown` and narrow properly, or define a typed `ApiError` interface.
_Severity: low · Effort: low_

**[COR-6]** `alert()` used for error display in chat public page
`src/pages/chat/EmailGate.tsx:27`
Inconsistent with sonner toast pattern used everywhere else. Breaks UX on mobile and blocks rendering.
_Severity: low · Effort: low_

**[COR-7]** `fetchEmployees` in OutletsPage has no error handling
`src/pages/admin/outlets/OutletsPage.tsx:75-78`
```ts
async function fetchEmployees() {
  const res = await api.get("/employees", { params: { include_inactive: false } });
  setEmployees(res.data);
}
```
Called in `useEffect` without `await` or `.catch()`. A network failure silently leaves `employees = []` — employee assignment UI breaks with no feedback.
_Severity: medium · Effort: low_

---

### 2. Maintainability — C+

#### High

**[MNT-1]** `CustomersPage.tsx` — 1387-line monolith with 8+ nested sub-components
`src/pages/admin/customers/CustomersPage.tsx`
The file defines `CustomerChatHistorySheet`, `OptOutSection`, `InsightsPanel`, `NotesPanel`, `PreferredChannelSection`, `LinkedAccountsSection`, `MergeDialog`, `SuggestedMergesDialog`, and the top-level `CustomersPage` all in one file. Each sub-component has its own state, fetch logic, and UI — they should be extracted to `customers/components/` with their own files.
_Severity: high · Effort: medium_

**[MNT-2]** `AppointmentsPage.tsx` — 662 lines mixing calendar, table, form, filters, banners
`src/pages/admin/appointments/AppointmentsPage.tsx`
Calendar view, table view, edit form, new-appointment form, pending-confirmation banner, and employee/service filters are all in a single component. Split into: `AppointmentsCalendarView`, `AppointmentsTableView`, `EditAppointmentSheet`, `PendingConfirmationsBanner`.
_Severity: high · Effort: medium_

**[MNT-3]** `BlastsPage.tsx` — 737 lines with compose form, history list, and detail panel
`src/pages/admin/blasts/BlastsPage.tsx`
Similarly oversized. `BlastComposeSheet` and `BlastDetailSheet` should be separate components.
_Severity: medium · Effort: medium_

#### Medium

**[MNT-4]** `setSelectedOutletId` is not memoized in outlet context
`src/lib/outletContext.tsx`
The context provider value object is recreated on every render because `setSelectedOutletId` is a plain inline function rather than `useCallback`. All consumers re-render unnecessarily.
_Severity: medium · Effort: low_

**[MNT-5]** Missing `navigate` and `location` in `useEffect` dependency arrays
`src/lib/outletContext.tsx`
Effects that call `navigate(...)` or read `location` don't list them as deps. React's exhaustive-deps rule would flag these.
_Severity: low · Effort: low_

**[MNT-6]** `RequireRole` only supports equality check — no multi-role support
`src/lib/auth.tsx:108`
```ts
if (!user || user.role !== role) return null;
```
Admin and outlet_admin both need access to many of the same pages. Callers work around this by rendering `<RequireRole role="admin">` and `<RequireRole role="outlet_admin">` side by side. A `roles: UserRole[]` prop would be cleaner.
_Severity: low · Effort: low_

---

### 3. Testing — B

#### Positive

- 28 test files covering ~56% of source files — good for an admin SPA of this complexity.
- `pageSmoke.test.tsx` provides fast render-pass guarantees for 8 core pages.
- `AppointmentsPage.test.tsx` (484 lines) is a genuinely thorough behavioral test covering role-based rendering, view toggling, CRUD flows, and filter interactions.
- `TakeoverPanel.test.tsx` (346 lines) tests async polling, message streaming, and snippet selection.
- `CustomerSearchInput.test.tsx` and `MultiSelectFilter.test.tsx` test reusable UI components in isolation — a good pattern.
- `vi.hoisted()` is used correctly to create mock factories that are hoisted before imports.

#### Gaps

**[TST-1]** No test coverage for auth pages
`src/pages/admin/auth/LoginPage.tsx` — only a smoke test in `pageSmoke.test.tsx`, no submit-path test
`src/pages/admin/auth/ChangePasswordPage.tsx` — no dedicated test file at all
Login is critical user flow; at minimum test: successful login → navigate, failed login → error message, role-based redirect.
_Severity: medium · Effort: low_

**[TST-2]** No test for `useSSE` hook
`src/lib/useSSE.ts` — 0 tests
The SSE connection logic and escalation counter are completely untested. A unit test mocking `EventSource` would catch the token-exposure bug and reconnect logic.
_Severity: medium · Effort: medium_

**[TST-3]** No test for `useWebSocket` hook
`src/lib/useWebSocket.ts` — 0 tests
Terminal close-code handling (4000, 1006) and delta-message assembly are non-trivial and worth unit-testing with a mock `WebSocket`.
_Severity: low · Effort: medium_

**[TST-4]** No test coverage for `ScheduleCalendar.tsx`, `OutletPages.tsx`, `StaffPages.tsx`
`src/pages/admin/availability/ScheduleCalendar.tsx`
`src/pages/outlet/OutletPages.tsx`
`src/pages/staff/StaffPages.tsx`
_Severity: low · Effort: low_

**[TST-5]** Tests reference `window.__auth_token__ = null` without a type declaration
Multiple test files — `window.__auth_token__` is declared in `auth.tsx` global augmentation, but tests set it to `null` directly without checking if the types are imported/available. In strict mode this could cause type errors.
_Severity: low · Effort: low_

---

### 4. Security — D

#### Critical

**[SEC-1]** JWT token transmitted as URL query parameter
`src/lib/useSSE.ts:20`
```ts
const es = new EventSource(`/api/admin/notifications?token=${token}`);
```
`EventSource` does not support custom headers — the common workaround is either:
1. Use a short-lived, single-use SSE token obtained from a `/auth/sse-token` endpoint.
2. Switch to WebSocket (which this app already supports) with a proper upgrade handshake carrying the Authorization header.
3. Use `fetch` + `ReadableStream` instead of `EventSource` — this allows setting Authorization headers.

The current implementation exposes the long-lived JWT in: browser history, server access logs, proxy/CDN logs, referrer headers from any external script on the page.
_Severity: critical · Effort: medium_

#### Low (no action required, observed clean)

- No `dangerouslySetInnerHTML` usage found.
- No `eval()` or `Function()` constructor usage found.
- No hardcoded secrets or API keys.
- All user inputs flow through form state (`useState`) — no direct DOM manipulation.
- Axios 401 interceptor correctly handles unauthorized responses and clears token.
- `window.__auth_token__` global is cleared on logout/401.
- `crypto.getRandomValues()` used for password generation (not `Math.random()`).

---

### 5. Performance — B

#### Good

- `useMemo` used correctly for `Fuse` index construction in `OutletsPage.tsx:57`, `CustomerSearchInput.tsx:149`, `EmployeesPage.tsx` — prevents re-indexing on every render.
- `useCallback` used consistently for `setToken`/`clearToken` in `auth.tsx` and for connect functions in `useWebSocket.ts`.
- `useRef` + `connectRef` pattern in `useWebSocket.ts:16` correctly avoids stale closures in `setTimeout` callbacks.
- `CustomerSearchInput` limits search results to 8 items — prevents large DOM from search dropdown.

#### Findings

**[PRF-1]** `setInterval` polling in `TakeoverPanel` (3s) and `LiveQueuePage` (10s) without cleanup verification
`src/pages/admin/live-queue/TakeoverPanel.tsx` and `LiveQueuePage.tsx`
Both use `setInterval(fetchXxx, N)` but the cleanup only calls `clearInterval(id)`. If the component unmounts mid-fetch, the state update runs on an unmounted component. Wrap in an `isMounted` ref or use abort controllers.
_Severity: medium · Effort: low_

**[PRF-2]** `OutletContext` re-renders all consumers on every provider render
`src/lib/outletContext.tsx`
Context value object is recreated on every render (`{ selectedOutletId, setSelectedOutletId }`). Memoize the value with `useMemo` or split into separate contexts for reading and writing.
_Severity: low · Effort: low_

**[PRF-3]** No bundle splitting beyond Vite defaults
`vite.config.ts` has no `manualChunks` configuration. `FullCalendar` (~300KB), `@tanstack/react-query`, and admin page code are all bundled together. Given the separate `chat.html` entry point, at minimum `FullCalendar` should be lazily imported on the appointments page.
_Severity: low · Effort: low_

---

### 6. Documentation — D

#### Critical

**[DOC-1]** `strict: true` not set in `tsconfig.app.json`
`frontend/tsconfig.app.json`
`"strict"` is absent, which means `strictNullChecks`, `strictFunctionTypes`, `strictBindCallApply`, `strictPropertyInitialization`, and `noImplicitAny` are all **off**. This allows `null`/`undefined` dereferences, unsound function types, and implicit `any` — all silently. Every `any` type in the codebase may be masking real type errors that TypeScript can't see.
_Severity: critical · Effort: low (enabling it will surface real bugs — treat revealed errors as findings)_

**[DOC-2]** No JSDoc on any exported functions, hooks, or components
`src/lib/auth.tsx`, `src/lib/useSSE.ts`, `src/lib/useWebSocket.ts`, `src/lib/outletContext.tsx`
None of the public-facing hooks have a single line of documentation explaining parameters, return values, or side effects.
_Severity: medium · Effort: low_

**[DOC-3]** No `.env.example` file
The `frontend/` directory has no `.env.example` even though `orval.config.ts` implies a running backend and the proxy config in `vite.config.ts` has 13 route rules. Onboarding requires reading `vite.config.ts` to understand the dev proxy setup.
_Severity: low · Effort: low_

**[DOC-4]** README has no testing or development workflow section
`frontend/README.md`
Setup and build sections exist but there is no mention of `npm run test`, vitest, or how to run the dev server for the chat page (`chat.html`).
_Severity: low · Effort: low_

---

### 7. Architecture — C+

#### Good

- Clean unidirectional dependency graph: pages → components/ui, pages → lib hooks, pages → api. No circular imports detected.
- `src/lib/` is a well-defined layer for shared hooks and context.
- Orval auto-generation of the API client (`src/api/generated/`) is a strong pattern — the generated types stay in sync with the backend OpenAPI spec.
- Dual entry point (`index.html` + `chat.html`) with separate page trees correctly separates the admin SPA from the public customer chat widget.
- Auth token management is centralized in `AuthProvider` with a single `window.__auth_token__` bridge for the axios interceptor.

#### Findings

**[ARC-1]** Domain interfaces re-declared in every page file
`AppointmentsPage.tsx`, `CustomersPage.tsx`, `BlastsPage.tsx`, `EmployeesPage.tsx`, `OutletsPage.tsx`, `UsersPage.tsx`, ...
Each page file declares its own `interface Employee`, `interface Service`, `interface Customer`, etc. These types are not shared even when they refer to the same API response shape. They should live in `src/api/types.ts` or `src/types/` and be imported where needed. This is also the reason the orval-generated types in `src/api/generated/` appear unused — pages don't import from them.
_Severity: high · Effort: medium_

**[ARC-2]** API client pattern is inconsistent: raw axios vs orval
`src/api/axios-instance.ts` is used directly in every page. `src/api/generated/api.ts` (orval) exists but pages bypass it and hand-craft their own request URLs and interfaces. Either commit to orval (use the generated typed functions) or remove it.
_Severity: medium · Effort: high_

**[ARC-3]** Page-level state management for fetched data — no TanStack Query usage
Despite `@tanstack/react-query` being a listed dependency (with `QueryClientProvider` wrapping every test), no page actually uses `useQuery` or `useMutation`. All data fetching uses `useState` + `useEffect` + manual loading/error flags. TanStack Query would eliminate ~30% of the state boilerplate, provide caching, deduplication, and proper background refetch — all of which the polling-based pages are manually implementing.
_Severity: medium · Effort: high_

**[ARC-4]** `src/components/ui/compat.tsx` exists without clear purpose
`src/components/ui/compat.tsx` — no test, no referencing import found. Likely a leftover.
_Severity: low · Effort: low_

---

## Praise — Exemplary Patterns

**WebSocket stale-closure avoidance** (`src/lib/useWebSocket.ts:16-53`)
The `connectRef` pattern is the correct solution to the classic "stale closure in setTimeout" React problem. Instead of recreating the `setTimeout` with an inline callback that captures a stale `connect`, the ref is kept up-to-date synchronously and the timer always calls the latest version. This is idiomatic, correct, and well-commented.

**Terminal close-code handling** (`src/lib/useWebSocket.ts:36-50`)
Distinguishing between clean server closure (4000), failed upgrade (1006 without handshake), and transient network drops — and retrying only for the latter — shows careful protocol-level thinking that prevents infinite reconnect loops against rejected conversations.

**Crypto-safe password generation** (`src/pages/admin/users/UsersPage.tsx:58-63`)
```ts
const array = new Uint32Array(14);
crypto.getRandomValues(array);
return Array.from(array, (v) => chars[v % chars.length]).join("");
```
Uses `crypto.getRandomValues()` (CSPRNG) instead of `Math.random()`. Correct choice for credential generation.

**`useCallback` on `setToken` / `clearToken`** (`src/lib/auth.tsx:59-85`)
Both auth mutation functions are correctly wrapped in `useCallback` with empty deps, making them stable across renders. Consumers who include them in `useEffect` dependency arrays won't trigger unnecessary re-runs.

**Axios 401 interceptor design** (`src/api/axios-instance.ts`)
The interceptor skips redirect on `/admin/login` and `/chat` paths, preventing infinite redirect loops on the login page and on the public chat widget. The `window.__auth_token__` bridge makes the token available to the interceptor without needing React context.

**Test fixture architecture** (`src/pages/admin/appointments/AppointmentsPage.test.tsx`)
`vi.hoisted()` for mock factory, typed fixture objects (`APPT_CONFIRMED`, `APPT_PENDING`, `APPT_CANCELLED`), separate `setAdminAuth()` / `setStaffAuth()` helpers, and `mockApi.get.mockImplementation` URL dispatch pattern — this is a robust, maintainable test setup that other pages should emulate.

**`CustomerSearchInput` keyboard navigation** (`src/components/ui/CustomerSearchInput.tsx:193-210`)
Full keyboard navigation (ArrowUp/Down, Enter to select, Escape to close), `onMouseDown` with `e.preventDefault()` to prevent focus loss before click registers, and `autoComplete="off"` to prevent browser autofill interference. Accessible and correct.

---

## Prioritized Finding Index

| ID     | Category        | Severity | Effort | Summary                                                    |
|--------|-----------------|----------|--------|------------------------------------------------------------|
| SEC-1  | Security        | critical | medium | JWT in SSE URL query param — exposed in logs and history   |
| DOC-1  | Documentation   | critical | low    | `strict: true` absent — null-safety off codebase-wide     |
| COR-1  | Correctness     | high     | low    | `useRefreshAuth` stale closure — missing effect deps       |
| COR-2  | Correctness     | high     | medium | SSE token in URL (also a correctness design flaw)          |
| ARC-1  | Architecture    | high     | medium | Domain types re-declared per-page, not shared              |
| MNT-1  | Maintainability | high     | medium | `CustomersPage.tsx` 1387-line monolith                     |
| MNT-2  | Maintainability | high     | medium | `AppointmentsPage.tsx` 662-line monolith                   |
| COR-3  | Correctness     | medium   | medium | ~15 floating promises in event handlers / intervals        |
| COR-4  | Correctness     | medium   | low    | 10+ silent empty catch blocks                              |
| TST-1  | Testing         | medium   | low    | No submit-flow tests for LoginPage                         |
| TST-2  | Testing         | medium   | medium | No tests for `useSSE` hook                                 |
| PRF-1  | Performance     | medium   | low    | setInterval polling without unmount-safe state guards      |
| ARC-2  | Architecture    | medium   | high   | Inconsistent: raw axios vs orval generated client          |
| ARC-3  | Architecture    | medium   | high   | TanStack Query installed but unused — all state is manual  |
| DOC-2  | Documentation   | medium   | low    | No JSDoc on any exported hooks/components                  |
| MNT-3  | Maintainability | medium   | medium | `BlastsPage.tsx` 737-line monolith                         |
| COR-5  | Correctness     | low      | low    | `err: any` in catch blocks, `extendedProps: any`           |
| COR-6  | Correctness     | low      | low    | `alert()` in public chat EmailGate                         |
| COR-7  | Correctness     | medium   | low    | `fetchEmployees` in OutletsPage has no error handling      |
| MNT-4  | Maintainability | medium   | low    | Context value not memoized — unnecessary consumer re-renders|
| MNT-5  | Maintainability | low      | low    | Missing `navigate`/`location` in useEffect deps            |
| MNT-6  | Maintainability | low      | low    | `RequireRole` doesn't support multi-role                   |
| PRF-2  | Performance     | low      | low    | OutletContext value recreated each render                  |
| PRF-3  | Performance     | low      | low    | No lazy import for heavy FullCalendar bundle               |
| TST-3  | Testing         | low      | medium | No tests for `useWebSocket` hook                           |
| TST-4  | Testing         | low      | low    | No tests for ScheduleCalendar, OutletPages, StaffPages     |
| TST-5  | Testing         | low      | low    | Tests set `window.__auth_token__` without import guard     |
| DOC-3  | Documentation   | low      | low    | No `.env.example` for frontend                             |
| DOC-4  | Documentation   | low      | low    | README missing test/dev workflow section                   |
| ARC-4  | Architecture    | low      | low    | `compat.tsx` appears to be unreferenced dead code          |

---

## Quick Wins (High-Impact, Low-Effort)

1. **Enable `"strict": true`** in `tsconfig.app.json` — will immediately surface null-safety issues the compiler has been ignoring. Fix each revealed error; do not add `// @ts-ignore`.
2. **Fix `useRefreshAuth` deps** (`auth.tsx:131`) — change `[]` to `[token, setToken]` or restructure to avoid the stale closure.
3. **Replace `err: any`** with `err: unknown` + narrowing in `AvailabilityPage.tsx:129,455` and use `extendedProps` type from FullCalendar in `AppointmentsPage.tsx:457,461`.
4. **Replace `alert()` with `toast.error()`** in `EmailGate.tsx:27` — one-line change.
5. **Add error toast to silent `catch {}`** blocks in `CustomersPage.tsx:271,304` and `OutletsPage.tsx:75-78` — prevents invisible failures.
6. **Memoize `OutletContext` value** with `useMemo` and `setSelectedOutletId` with `useCallback`.

---

*Generated by OpenCode codebase-review-js skill.*
