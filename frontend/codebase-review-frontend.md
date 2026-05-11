# Codebase Review Report — `frontend/`

> **Date:** 2026-05-11 · **Reviewer:** Automated Agent Review · **Scope:** All `src/**/*.ts`, `src/**/*.tsx` + root config files

---

## Executive Summary

| Category | Grade |
|---|---|
| **Correctness** | **D+** |
| **Maintainability** | **A-** |
| **Testing** | **A** |
| **Security** | **A** |
| **Performance** | **A-** |
| **Documentation** | **C+** |
| **Architecture** | **C** |
| **Weighted Overall** | **B** (≈3.0) |

**Files evaluated:** 128 (80 source + 48 test) · **Findings:** 72 total (15 Critical, 15 Warning, 42 Info)

### At a Glance

This is a well-typed, well-tested React 19 admin SPA with excellent TypeScript discipline (zero `any`, strict mode) and a comprehensive test suite (48 files, ~460 cases with sophisticated infrastructure). The main risks are **systematic floating promises** (async `fetchX()` calls without `await` in 15+ event handlers) and **pervasive inline business logic** in page components that would benefit from a service layer. Security posture is strong — no hardcoded secrets, proper `crypto.getRandomValues()` for password generation, and consistent error handling with zero silent catches.

---

## Summary Matrix

| | Quick (<10 min) | Medium (<1 hr) | Large (>1 hr) |
|---|---|---|---|
| **Critical** | 15 | 0 | 0 |
| **Warning** | 0 | 10 | 5 |
| **Info** | 20 | 15 | 7 |

---

## Findings by Category

### Correctness — D+

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Critical | Quick | `src/pages/admin/appointments/AppointmentsPage.tsx` | 286 | `fetchAppointments()` not awaited — promise floats after save |
| 2 | Critical | Quick | `src/pages/admin/appointments/AppointmentsPage.tsx` | 583 | `fetchAppointments()` not awaited — promise floats in onDone callback |
| 3 | Critical | Quick | `src/pages/admin/availability/AvailabilityPage.tsx` | 125 | `fetchRules()` not awaited after rule creation |
| 4 | Critical | Quick | `src/pages/admin/availability/AvailabilityPage.tsx` | 451 | `fetchRules()` not awaited in save onClick |
| 5 | Critical | Quick | `src/pages/admin/blasts/BlastsPage.tsx` | 175 | `fetchBlasts()` not awaited after blast save |
| 6 | Critical | Quick | `src/pages/admin/customers/CustomersPage.tsx` | 79 | `fetchCustomers()` not awaited after toggle |
| 7 | Critical | Quick | `src/pages/admin/customers/CustomersPage.tsx` | 406 | `fetchCustomers()` not awaited after reactivation |
| 8 | Critical | Quick | `src/pages/admin/employees/EmployeesPage.tsx` | 161 | `fetchEmployees()` not awaited after submit |
| 9 | Critical | Quick | `src/pages/admin/employees/EmployeesPage.tsx` | 195 | `fetchLeaves()` not awaited after add |
| 10 | Critical | Quick | `src/pages/admin/outlets/OutletsPage.tsx` | 93 | `fetchOutlets()` not awaited after create |
| 11 | Critical | Quick | `src/pages/admin/services/ServicesPage.tsx` | 74 | `fetchServices()` not awaited after submit |
| 12 | Critical | Quick | `src/pages/admin/users/UsersPage.tsx` | 213–214 | `fetchUsers()` + `fetchEmployees()` not awaited after create |
| 13 | Critical | Quick | `src/pages/admin/templates/MetaConfigTab.tsx` | 74 | `fetchConfigs()` not awaited after save |
| 14 | Critical | Quick | `src/pages/admin/templates/ReplySnippetsTab.tsx` | 135 | `fetchSnippets()` not awaited after delete |
| 15 | Critical | Quick | `src/pages/admin/closures/ClosuresPage.tsx` | 158 | `fetchClosures()` not awaited after submit |

> **Pattern note:** All 15 Critical findings follow the same pattern — an async `fetchX()` data refresh function is called without `await` after an API mutation. The same pattern also appears in `NotesPanel.tsx:L134`, `OutletServicesPage.tsx:L31`, `ScheduleCalendar.tsx:L377+L399+L405`, `UsersPage.tsx:L258-259+L267-268`, `CustomersPage.tsx:L389`, `BlastsPage.tsx:L191`, `EmployeesPage.tsx:L205+L232`, `ServicesPage.tsx:L104+L109`, `AvailabilityPage.tsx:L176`, `ClosuresPage.tsx:L170`, and `OutletsPage.tsx:L154` — approximately 31 total instances across 17 files.
>
> **Mitigating factor:** Each `fetchX()` function contains its own `try/catch` block with `setState` error handling, so errors are not truly silently swallowed. The practical risk is UI staleness (stale data rendered briefly) rather than data loss. Still, adding `await` or `void fetchX()` would make intent explicit and satisfy lint rules.

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| — | Info | — | Multiple files | — | **useEffect `.then()` chains** in `AppointmentsPage.tsx:L78-82`, `NewAppointmentForm.tsx:L48-52`, `AvailabilityPage.tsx:L69-73`, `ScheduleCalendar.tsx:L155-159` are idiomatic React (`.then().catch()` handled). Not truly floating but listed for completeness. |

---

### Maintainability — A-

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Info | Large | `src/pages/admin/users/UsersPage.tsx` | 147–633 | Component is 486 lines — largest in codebase |
| 2 | Info | Large | `src/pages/admin/appointments/AppointmentsPage.tsx` | 33–605 | Component is 572 lines |
| 3 | Info | Large | `src/pages/admin/blasts/BlastsPage.tsx` | 22–576 | Component is 554 lines |
| 4 | Info | Large | `src/pages/admin/employees/EmployeesPage.tsx` | 52–523 | Component is 471 lines |
| 5 | Info | Large | `src/pages/admin/availability/AvailabilityPage.tsx` | 27–483 | Component is 456 lines |
| 6 | Info | Large | `src/pages/admin/availability/ScheduleCalendar.tsx` | 142–487 | Component is 345 lines |
| 7 | Info | Large | `src/pages/admin/outlets/OutletsPage.tsx` | 28–457 | Component is 429 lines |
| 8 | Info | Large | `src/pages/admin/customers/CustomersPage.tsx` | 24–446 | Component is 422 lines |
| 9 | Info | Medium | `src/pages/admin/templates/ReplySnippetsTab.tsx` | 41–359 | Component is 318 lines |
| 10 | Info | Medium | `src/pages/admin/appointments/NewAppointmentForm.tsx` | 16–341 | Component is 325 lines |
| 11 | Info | Medium | `src/pages/admin/closures/ClosuresPage.tsx` | 48–348 | Component is 300 lines |
| 12 | Info | — | Multiple files | — | Magic strings: role literals `"admin"`, `"outlet_admin"`, `"staff"` in `App.tsx:L39,48,59`, `LoginPage.tsx:L22-31`, `ProtectedRoute.tsx:L6-9`, `AdminLayout.tsx:L31-49`, `OutletSelectPage.tsx:L12` |
| 13 | Info | — | Multiple files | — | Magic strings: status strings `"cancelled"`, `"pending_confirmation"`, `"confirmed"` in `AppointmentsPage.tsx:L476-491`, `PendingBanner.tsx:L49`, `AgendaPanel.tsx:L49` |
| 14 | Info | — | Multiple files | — | Magic strings: API path strings `"/employees"`, `"/services"`, `"/customers"` repeated across 15+ page components |
| 15 | Info | — | `src/pages/admin/availability/AvailabilityPage.tsx` | 185, 192, 323 | Magic string `"__global__"` used as grouping key for global rules |
| 16 | Info | — | Multiple files | — | ~30 `console.warn`/`console.error` calls across 15 production files (e.g., `BlastsPage.tsx:L69,87,144,178,193,203`, `OutletsPage.tsx:L66,78,112,129,141,207`) |
| 17 | Info | — | `src/pages/admin/users/UsersPage.tsx` | 75 | `document.execCommand("copy")` — deprecated DOM API used as clipboard fallback |
| 18 | Info | — | `src/pages/admin/availability/ScheduleCalendar.tsx` | 45–48 | 8 hardcoded hex color strings for employee colors |
| 19 | Info | — | `src/pages/admin/appointments/NewAppointmentForm.tsx` | 131 | Magic number `60000` (ms per minute) without named constant |
| 20 | Info | — | `src/pages/admin/live-queue/LiveQueuePage.tsx` | 92 | Magic number `10000` (10-second polling interval) |
| 21 | Info | — | `src/pages/chat/App.tsx` | 9, 16, 36 | `"conversation_id"` sessionStorage key repeated 3 times |
| 22 | Info | — | `src/pages/chat/ConversationThread.tsx` | 21, 23, 25 | `"customer"` / `"staff"` role strings repeated for styling |

---

### Testing — A

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Info | — | `src/components/DevToolbar.test.tsx` | — | No failure path tests (only success flows) |
| 2 | Info | — | `src/components/ui/button.test.tsx` | — | No failure path tests (UI component, acceptable) |
| 3 | Info | — | `src/pages/admin/__tests__/pageSmoke.test.tsx` | multiple | Several `expect(document.body).toBeTruthy()` — trivial assertions acceptable for smoke tests |
| 4 | Info | — | `src/components/ui/badge.test.tsx` | 71 | Weak assertion `expect(document.body).toBeTruthy()` |
| 5 | Info | — | `src/pages/admin/layout/AdminLayout.test.tsx` | 131 | Weak assertion `expect(document.body).toBeTruthy()` |
| 6 | Info | — | Multiple files | — | No accessibility (aXe) testing across any test file |
| 7 | Info | — | Multiple files | — | No snapshot tests for UI components (Badge, Button, Input) |

**Testing stats:** 48 test files, ~460 test cases, 0 `.only`/`.skip`/`console.log`, ~1:1 test-to-source file ratio.

---

### Security — A

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Info | — | `src/pages/admin/users/UsersPage.tsx` | 75 | `document.execCommand("copy")` deprecated — not a security vulnerability but a deprecated API |
| 2 | Info | — | `src/api/axios-instance.ts` | 19 | 401 status check redirects to `/admin/login` — correct pattern, no issue |

**No findings:** Zero hardcoded secrets, zero `eval()`, zero `dangerouslySetInnerHTML`, zero SQL injection vectors, zero `Math.random()` for security-sensitive values.

---

### Performance — A-

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Info | — | `src/pages/admin/availability/ScheduleCalendar.tsx` | 221–312 | Full event construction with multiple type-specific formatting branches runs on every render — could be memoized with `useMemo` |
| 2 | Info | — | `src/pages/admin/customers/CustomersPage.tsx` | — | Fuse.js search initialized inline — could be memoized to avoid re-creation on every render |

**No findings:** No synchronous I/O, no N+1 query patterns, no unbounded bundle imports.

---

### Documentation — C+

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Info | Medium | 77 of 80 source files | — | Exported functions/components lack JSDoc documentation |
| 2 | Info | Quick | `package.json` | — | Missing `"description"` field |

**Present and good:** `README.md` with Setup, Test, Lint, API Client, Build sections. TypeScript `strict: true` enables type-level documentation. JSDoc exists on `AppointmentsPage.tsx:L21-32`, `BlastsPage.tsx:L14-21`, and `ScheduleCalendar.tsx:L67-76`.

---

### Architecture — C

| # | Severity | Effort | File | Line(s) | Description |
|---|---|---|---|---|---|
| 1 | Warning | Large | `src/pages/admin/appointments/AppointmentsPage.tsx` | 85–296 | Full CRUD business logic inline: API calls, data transformation, filtering, event color mapping, conflict handling, edit/save with change detection |
| 2 | Warning | Large | `src/pages/admin/blasts/BlastsPage.tsx` | 64–204 | Blast lifecycle management inline: compose, filter criteria JSON parsing, template var substitution, media upload, send workflow |
| 3 | Warning | Large | `src/pages/admin/availability/AvailabilityPage.tsx` | 113–466 | Delete-then-recreate edit pattern with rollback logic, rule grouping/sorting inline |
| 4 | Warning | Large | `src/pages/admin/employees/EmployeesPage.tsx` | 121–233 | Employee creation/editing with service+outlet diffing algorithm, leave CRUD, deactivation |
| 5 | Warning | Large | `src/pages/admin/outlets/OutletsPage.tsx` | 117–212 | Multi-step admin change with employee link sync, assignment management |
| 6 | Warning | Medium | `src/pages/admin/customers/CustomersPage.tsx` | 57–406 | Customer fetching, profile editing, deactivation/reactivation all inline |
| 7 | Warning | Medium | `src/pages/admin/availability/ScheduleCalendar.tsx` | 77–412 | Complex `mergeCalendarBlocks` algorithm (63 lines), full event construction, type-based delete dispatch |
| 8 | Warning | Medium | `src/pages/admin/users/UsersPage.tsx` | 202–289 | User CRUD, password generation, role-based validation, employee linking |
| 9 | Warning | Medium | `src/pages/admin/closures/ClosuresPage.tsx` | 72–170 | Multi-outlet aggregation, delete-and-recreate update pattern |
| 10 | Warning | Medium | `src/pages/admin/services/ServicesPage.tsx` | 65–109 | Service CRUD with impact checking inline |
| 11 | Info | Large | Global | — | No service/API layer — all API calls made directly from page components via `api` (axios instance) |
| 12 | Info | — | `src/api/axios-instance.ts` | — | Auth interceptor + 401 redirect logic centralized (good) |
| 13 | Info | — | `src/lib/auth.tsx`, `src/lib/appConfig.tsx`, `src/lib/outletContext.tsx` | — | Centralized context providers for auth, config, outlet selection (good) |
| 14 | Info | — | `src/components/ui/index.ts` | — | Barrel file is re-export only (good pattern) |

---

## Prioritized Action Items

### Immediate (Quick fixes, <10 min each)

| Priority | Finding | Fix |
|---|---|---|
| 1 | 15 floating `fetchX()` calls | Add `await` to each call (or prefix with `void` for explicit fire-and-forget) |
| 2 | Magic string `"__global__"` | Extract to named constant `GLOBAL_RULE_KEY` |
| 3 | `"conversation_id"` repeated 3× | Extract to `SESSION_KEY_CONVERSATION_ID` |
| 4 | `60000` ms magic number | Extract to `MS_PER_MINUTE` constant |
| 5 | `10000` polling interval | Extract to `POLL_INTERVAL_MS` constant |

### Short-term (Medium effort, <1 hr each)

| Priority | Finding | Fix |
|---|---|---|
| 6 | Role magic strings | Create `roles.ts` constants file: `ROLE_ADMIN`, `ROLE_STAFF`, `ROLE_OUTLET_ADMIN` |
| 7 | Status magic strings | Define status enums or constants per domain (`AppointmentStatus`, `BlastStatus`) |
| 8 | ~30 console.warn/error | Replace with structured logging or remove if toast notifications exist |
| 9 | Hardcoded hex colors | Extract `EMPLOYEE_COLORS` and status color maps to theme constants |
| 10 | API path strings | Create `apiPaths.ts` with typed path builders |

### Long-term (Large effort, >1 hr each)

| Priority | Finding | Fix |
|---|---|---|
| 11 | God components (10 files >300 lines) | Extract hooks: `useAppointments()`, `useEmployees()`, etc. to separate data logic from rendering |
| 12 | No service layer | Create `src/services/` with typed API functions; components call services, not axios directly |
| 13 | Inline business logic | Move data transformation (filtering, sorting, event mapping) to utility functions or hooks |
| 14 | Missing JSDoc | Add JSDoc to all exported components and hooks (77 files) |

---

## Highlights — What This Codebase Does Well

1. **Testing excellence** — 48 test files with ~460 test cases. Sophisticated infrastructure: custom `FakeWebSocket` class with trigger helpers, SSE stream simulator via `ReadableStream`, factory helpers (`makeCustomer`, `makeAppt`), and table-driven parametric tests. Zero `.only`/`.skip`/`console.log` in tests. Nearly 1:1 test-to-source file ratio.

2. **Zero `any` types** — Across all 80 source files and 48 test files, not a single `any`, `@ts-ignore`, `@ts-nocheck`, or non-null assertion (`!`). TypeScript `strict: true` is enabled and respected throughout. Type assertions (`as`) are used sparingly and appropriately for error type narrowing.

3. **Correct password generation** — `UsersPage.tsx:L61` uses `crypto.getRandomValues()` instead of `Math.random()` — the right choice for security-sensitive values.

4. **Consistent error handling** — Every `catch` block contains substantive logic (toast notifications, state updates, or `console.error`). Zero empty catches across the entire codebase.

5. **Co-located domain types** — Each feature domain has its own `types.ts` and `constants.ts` (e.g., `appointments/types.ts`, `blasts/types.ts`, `customers/constants.ts`). This keeps domain knowledge close to where it's used.

6. **Clean dependency structure** — Zero circular imports. `api/axios-instance.ts` is the single Axios instance used throughout. Auth, config, and outlet contexts are centralized. Barrel files (`index.ts`) are re-export only.

7. **Multi-role access control** — Consistent role-based UI rendering (`admin`, `outlet_admin`, `staff`) with dedicated route guards (`ProtectedRoute.tsx`, `RequireRole` component) and thorough test coverage of permission boundaries.

---

## Grade Rationale

- **Correctness D+:** 31 floating promise instances across 17 files. While each function contains its own `try/catch` (mitigating error swallowing), the systematic pattern violates the floating promise rule. All instances follow the same pattern and would be fixed by a single mechanical sweep (adding `await` or `void`).

- **Maintainability A-:** Zero Warnings or Critical findings. Many Info-level findings (large components, magic strings, console statements) but no architectural maintainability blockers. No circular dependencies, no unused imports, no deep nesting.

- **Testing A:** Exemplary test discipline. 48 files, ~460 cases, sophisticated infrastructure. Only 3 weak `toBeTruthy()` assertions and no accessibility testing prevent an A+.

- **Security A:** Strong posture. No secrets, no eval, proper crypto usage, consistent auth patterns. One deprecated API (`execCommand`) is the only Info finding.

- **Performance A-:** No significant issues. Minor opportunities for memoization in calendar event construction and search initialization.

- **Documentation C+:** Good README but sparse JSDoc (only 3/80 files). TypeScript strict mode partially compensates by enforcing type-level documentation.

- **Architecture C:** Pervasive inline business logic in page components is the primary concern. No service layer exists — all API calls are made directly via axios. The codebase would benefit significantly from extracting hooks (`useX()` patterns) or a service layer to separate data orchestration from rendering.

- **Overall B (≈3.0):** Weighted average pulled up by strong Testing (A) and Security (A) grades, pulled down by Correctness (D+) and Architecture (C). The floating promises are the most actionable finding — a single mechanical fix across 17 files would raise Correctness to B+ and the overall grade to B+.
