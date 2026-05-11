# Codebase Review — halo

**Project:** halo v0.1.0
**Reviewed:** 2026-05-11
**Reviewer:** OpenCode
**Scope:** `src/halo/` (~120 source files, ~185 non-migration .py files, 389 test functions)
**Stack:** Python 3.12 · FastAPI · pydantic-ai · SQLAlchemy 2.x async · asyncpg · PostgreSQL 17 · Alembic · Click · DBOS · APScheduler · React 19 + Vite (frontend not in scope)

---

## Grade Summary

| Category | Grade | Weight |
|---|---|---|
| Correctness | B+ | 20% |
| Maintainability | B- | 20% |
| Testing | B+ | 15% |
| Security | B | 15% |
| Performance | B- | 15% |
| Documentation | C+ | 10% |
| Architecture | B | 15% |
| **Overall** | **B** | |

---

## Correctness — B+

The codebase is fundamentally correct. Null checks use `is None` throughout, no bare `except:` clauses exist, no mutable default arguments were found, and exception chains are preserved properly (e.g., `raise ... from None` in JWT handling). The async patterns are largely correct with proper use of `async with session`.

### Findings

**[WARNING / QUICK]** `src/halo/domain/appointments/service.py:119`
`asyncio.create_task(_notify_booking_cancellation(result))` fires without a `done_callback` for error logging. The confirmation path at line 83 correctly adds a `done_callback` that logs `t.exception()`. The cancel path silently drops any notification failure. Fix: add the same done_callback pattern as the confirmation task.

```python
# Confirmation path (correct — has done_callback)
task = asyncio.create_task(_notify_booking_confirmation(result))
task.add_done_callback(
    lambda t: (
        _logger.error("Booking notification failed", exc_info=t.exception())
        if t.exception()
        else None
    )
)

# Cancel path (missing done_callback — silent failures)
asyncio.create_task(_notify_booking_cancellation(result))  # BUG
```

---

## Maintainability — B-

Type annotations are thorough throughout — all public functions are annotated, `Mapped[T]` is used for SQLAlchemy columns, and `str | None` union syntax is used consistently. The DAO/service separation is clean and reusable. These are real strengths.

However, several functions have accumulated excessive complexity and length, making them difficult to reason about or test in isolation.

### Findings

**[WARNING / LARGE]** `src/halo/domain/availability/service.py:123` — `list_calendar_blocks`
Approximately 230 lines long with very high cyclomatic complexity. The method iterates `employee_ids × date_range` and, for each (employee, date) pair, checks business closures, employee leaves, availability overrides, schedules, and finally falls back to availability rules. This single method owns the entire calendar computation. Extracting helpers per concern (e.g., `_is_closed_day`, `_apply_override`, `_apply_schedule`) would reduce complexity and enable targeted unit tests.

**[WARNING / LARGE]** `src/halo/integrations/meta/webhook.py:102` — `_do_process_event`
Approximately 170 lines long. This function handles customer lookup/creation, conversation management, opt-out checks, guardrail evaluation, agent invocation, and SSE notification — effectively the entire inbound message lifecycle in a single function. Decompose into focused helpers (e.g., `_resolve_customer`, `_check_opt_out`, `_invoke_agent`).

**[WARNING / MEDIUM]** `src/halo/domain/customers/insights.py:~120` — `_compute_stats`
Approximately 200 lines long and contains an N+1 query loop (see Performance). The method conflates data fetching with computation. Splitting fetch and compute phases would improve both readability and testability.

**[INFO / MEDIUM]** `src/halo/infrastructure/orm.py` — monolith ORM file (521 lines, 26 models)
All ORM classes live in a single file. While it works and avoids circular imports, splitting into per-domain sub-modules (e.g., `infrastructure/orm/appointments.py`, `infrastructure/orm/customers.py`) and re-exporting from `orm.py` would improve navigability as the schema grows.

---

## Testing — B+

The test suite is a genuine strength: 389 test functions across ~55 files, covering a meaningful unit-to-integration ratio. The `conftest.py` design is sophisticated — per-test TRUNCATE using a canonical `ALL_TABLES` list prevents deadlocks, `NullPool` prevents idle connections holding locks, and the DI override pattern (`deps._db = db`) makes integration tests clean and reliable.

### Findings

**[WARNING / QUICK]** `tests/conftest.py` and `tests/integration/conftest.py` — `_ALL_TABLES`/`ALL_TABLES` discrepancy with `AGENTS.md`
Both conftest files include `merge_suggestions` and `customer_links` (28 tables total), but `AGENTS.md` documents 26 canonical tables and does not list these two. If `AGENTS.md` is the authoritative reference, it is out of date. The conftests must stay byte-for-byte identical per AGENTS.md rules — verify both files agree and update AGENTS.md to reflect the actual 28-table list.

**[INFO / MEDIUM]** `src/halo/agent/tools/` — no dedicated unit tests
`employees.py`, `services.py`, `chat.py`, and other agent tool files have no direct unit test file. These are exercised indirectly via integration tests but the fast-feedback unit test layer is absent. Adding focused unit tests with mocked DAOs/services would catch regressions in tool logic without requiring a database.

**[INFO / QUICK]** Root-level test files alongside `tests/unit/` and `tests/integration/`
13 test files live directly in `tests/` (e.g., `test_dao.py`, `test_chat_dao.py`). These blur the unit/integration distinction. Consider migrating them into the appropriate subdirectory so `make test-unit` and `make test-integration` selectors remain precise.

---

## Security — B

The security posture is solid for a development-stage application. Parameterized queries via SQLAlchemy ORM prevent SQL injection. Meta webhook HMAC signature verification uses `hmac.compare_digest` (constant-time). Passwords use bcrypt. API secrets use `SecretStr`. JWT tokens support revocation via a blacklist table.

### Findings

**[WARNING / QUICK]** `src/halo/settings.py:57` — hardcoded fallback `secret_key`
```python
secret_key: str = "dev-secret-key-do-not-use-in-production"
```
The string's name warns against use, but if `HALO__AUTH__SECRET_KEY` is absent from the environment (misconfigured deploy), the application silently starts with a known weak key. Change the default to `""` and add a validator that raises `ValueError` at startup when the key is empty or equals the development placeholder.

**[WARNING / QUICK]** `src/halo/cli/seed.py:237` — hardcoded seed password
```python
_ADMIN_PASSWORD = "glowspa2026"
```
This is a demo/dev seed file, but it is committed to the repository. If the seed command is ever run against a production database, a known password is assigned. Read the password from an environment variable with a fallback that generates a random password and prints it — or fail loudly.

**[INFO / QUICK]** `src/halo/settings.py` — `cookie_secure: bool = False` default
The default disables the `Secure` cookie flag. Fine for local dev, but a misconfigured production deploy would send auth cookies over plain HTTP. Consider defaulting to `True` and overriding to `False` only in dev environments.

---

## Performance — B-

The async architecture is well-structured and avoids blocking I/O in async contexts. Connection pooling is correctly configured. However, several confirmed N+1 query patterns exist in code paths that run per-request.

### Findings

**[WARNING / MEDIUM]** `src/halo/domain/customers/service.py:180` — N+1 in `get_linked`
```python
for cid in all_ids:
    c = await self._dao.get_by_id(cid)   # one SELECT per customer
    if c is not None:
        customers.append(c)
```
`all_ids` is a Python set of customer IDs. Replace with a single `WHERE id = ANY(:ids)` query in the DAO.

**[WARNING / MEDIUM]** `src/halo/domain/customers/insights.py:~120` — N+1 in `_compute_stats`
For each appointment in the customer's history, a separate `SELECT` against `EmployeeOutletORM` is issued to resolve the outlet for that appointment's employee. Replace with a join or a pre-fetched `employee_id → outlet` mapping loaded once before the loop.

**[WARNING / MEDIUM]** `src/halo/domain/availability/service.py:~260` — N×M queries in `list_calendar_blocks`
In the availability-rules fallback branch, `self._rule_dao.get_employee_rules(emp_id, weekday)` is called inside a nested `while current <= to_date` loop over each `emp_id`. For a 6-week calendar with 10 employees, this produces up to 420 queries. Pre-fetch all rules per employee before the date loop, then filter by weekday in Python.

---

## Documentation — C+

Agent tool docstrings are excellent and functionally necessary — pydantic-ai uses them as LLM tool descriptions. `AGENTS.md` and `README.md` are thorough developer references. Named constants (e.g., `_MAX_CALENDAR_RANGE_DAYS = 42`) are used instead of magic numbers.

However, the vast majority of public service and DAO classes and their methods have no docstrings whatsoever. For a project with multiple bounded contexts, this creates friction when onboarding contributors or returning to infrequently touched domains.

### Findings

**[INFO / QUICK × MANY]** Domain DAOs and services — no docstrings
Classes like `AppointmentService`, `AvailabilityService`, `CustomerDAO`, and their public methods have no docstrings. Even a one-line summary per class and per non-obvious method would significantly reduce cognitive load. Prioritize the complex services: `AvailabilityService`, `AppointmentService`, `CustomerInsightsService`.

**[INFO / QUICK]** No `CONTRIBUTING.md`
The project has comprehensive `AGENTS.md` and `.opencode/guidelines/` files, but no `CONTRIBUTING.md` to orient external or new contributors. Even a short file pointing to `AGENTS.md` would suffice.

---

## Architecture — B

The layered architecture is clean and consistently applied: FastAPI routes → `deps.py` → service → DAO → ORM. Bounded contexts under `src/halo/domain/` are well-separated. pydantic-settings with nested delimiter provides centralized, type-safe configuration. The union-return error model (`Appointment | ConflictError`) is an excellent pattern for expected domain failures.

### Findings

**[WARNING / MEDIUM]** `src/halo/domain/appointments/service.py` — domain layer imports from `api.deps`
`_notify_booking_confirmation` and `_notify_booking_cancellation` call `_get_db_instance()` which is imported from `src/halo/api/deps.py`. This creates an upward dependency: the domain layer depends on the API layer. The correct direction is domain → infrastructure only. The database instance should be injected into the notification functions, or the functions should be lifted to a higher layer (e.g., a dedicated notification service that the API layer wires up).

**[WARNING / LARGE]** `src/halo/integrations/meta/webhook.py:102` — SRP violation in `_do_process_event`
This 170-line function performs customer resolution, conversation management, opt-out handling, guardrail evaluation, agent invocation, and SSE notification. Each of these is a distinct responsibility. Extract into collaborating components: a `WebhookOrchestrator` service that delegates to `CustomerService`, `ConversationService`, and the agent — keeping the FastAPI handler thin.

**[INFO / MEDIUM]** `src/halo/api/deps.py` — module-level mutable global `_db`
```python
_db: Database | None = None
```
This works well for the test DI override pattern, but it is global mutable state at module scope. Document the pattern explicitly (it is in AGENTS.md but not at the call site) and ensure it is never mutated in production code paths outside of `create_app()`.

**[INFO / MEDIUM]** `src/halo/infrastructure/orm.py` — 521-line ORM monolith
Noted also under Maintainability. At the architecture level, placing all 26 ORM models in one file couples unrelated domain schemas. As the schema continues to grow, this becomes harder to navigate. Splitting by domain (with `__all__` re-exports) is lower risk than it appears since imports go through `orm.py` already.

---

## Praise — Exemplary Patterns

**1. Centralized pydantic-settings configuration** (`src/halo/settings.py`)
`env_nested_delimiter="__"`, nested `BaseModel` groups per concern (`AuthSettings`, `PostgresSettings`, `AzureOpenAISettings`), and `SecretStr` for all sensitive values. Zero `os.environ.get` calls scattered across the codebase. This is exactly how it should be done.

**2. Clean DAO + Service layering**
DAOs are `@dataclass` classes that accept `AsyncSession` directly — they do not manage session lifecycle. Services orchestrate DAO calls and own business rules. Routes call services only. No leaking of SQLAlchemy session objects past the service boundary. Consistent and easy to follow.

**3. Union return for expected domain failures** (`src/halo/domain/appointments/service.py`)
`create()` returns `Appointment | ConflictError` rather than raising an exception for booking conflicts. This forces callers to handle both outcomes explicitly and avoids exception-as-flow-control anti-patterns for expected domain conditions.

**4. Test isolation design** (`tests/conftest.py`, `tests/integration/conftest.py`)
The canonical `ALL_TABLES` TRUNCATE list with consistent ordering (preventing deadlocks), `NullPool` for test connections (no idle sessions holding locks), and the `deps._db` DI override pattern are sophisticated and correct. The `auth_client` fixture making a real JWT call rather than bypassing auth is a particularly good choice.

**5. JWT token blacklist** (`src/halo/domain/auth/service.py`)
Stateless JWT with a server-side blacklist table gives revocation support without a full session store. Exception chaining (`raise credentials_exception from None`) correctly prevents leaking token internals in stack traces.

**6. HMAC constant-time webhook verification** (`src/halo/integrations/meta/webhook.py`)
`hmac.compare_digest` is used for the Meta webhook signature check, preventing timing attacks. The verification is applied before any processing occurs.

**7. Agent guardrails** (`src/halo/agent/guardrails.py`)
Input injection detection and PII scrubbing of LLM outputs are implemented as explicit guardrail layers separate from agent tool logic. This is the correct architectural placement.

---

## Prioritized Finding Index

| # | File | Line | Severity | Effort | Category | Summary |
|---|---|---|---|---|---|---|
| 1 | `src/halo/domain/appointments/service.py` | 119 | Warning | Quick | Correctness | `create_task` cancel path missing done_callback — silent notification failures |
| 2 | `src/halo/settings.py` | 57 | Warning | Quick | Security | Hardcoded fallback `secret_key` used silently if env var absent |
| 3 | `src/halo/cli/seed.py` | 237 | Warning | Quick | Security | Hardcoded `_ADMIN_PASSWORD` committed to repo |
| 4 | `src/halo/domain/customers/service.py` | 180 | Warning | Medium | Performance | N+1 queries in `get_linked` — one SELECT per customer ID |
| 5 | `src/halo/domain/customers/insights.py` | ~120 | Warning | Medium | Performance | N+1 queries in `_compute_stats` — one SELECT per appointment |
| 6 | `src/halo/domain/availability/service.py` | ~260 | Warning | Medium | Performance | N×M queries in `list_calendar_blocks` availability-rules branch |
| 7 | `src/halo/domain/appointments/service.py` | ~200 | Warning | Medium | Architecture | Domain layer imports `_get_db_instance` from `api.deps` (layer inversion) |
| 8 | `src/halo/domain/availability/service.py` | 123 | Warning | Large | Maintainability | `list_calendar_blocks` ~230 lines, very high cyclomatic complexity |
| 9 | `src/halo/integrations/meta/webhook.py` | 102 | Warning | Large | Maintainability / Architecture | `_do_process_event` ~170 lines, SRP violation — full lifecycle in one function |
| 10 | `tests/conftest.py` / `tests/integration/conftest.py` | — | Warning | Quick | Testing | `ALL_TABLES` lists include `merge_suggestions`/`customer_links` not in AGENTS.md |
| 11 | `src/halo/infrastructure/orm.py` | — | Info | Medium | Architecture | 521-line monolith with all 26 ORM models — split by domain |
| 12 | `src/halo/agent/tools/` | — | Info | Medium | Testing | No dedicated unit tests for agent tool files |
| 13 | `src/halo/domain/*/service.py`, `dao.py` | — | Info | Quick × many | Documentation | Public classes and methods lack docstrings |
| 14 | `src/halo/settings.py` | ~60 | Info | Quick | Security | `cookie_secure: bool = False` default — risky in misconfigured prod deploys |
| 15 | `tests/` root | — | Info | Quick | Testing | 13 test files in `tests/` root blur unit/integration distinction |
