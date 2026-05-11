# Exception Hierarchy & FastAPI Handlers Design

**Date:** 2026-05-11
**Status:** Approved

---

## Problem

The codebase has three intertwined inconsistencies:

1. **All domain errors are `ValueError`** — "not found", "duplicate", "bad state", and "scheduling conflict" all raise the same exception type. Routes either misclassify errors (always 404 or always 409) or inspect message strings to disambiguate.
2. **`ConflictError` is a return value, not an exception** — `AppointmentService.create()` returns `Appointment | ConflictError`, requiring `isinstance` checks at every call site.
3. **HTTP error responses are inconsistent** — some routes use `ErrorDetail`, some use plain strings; `raise_conflict()`/`raise_not_found()` helpers exist but are not universally used; `admin_users.py` and `chat.py` are entirely off-pattern.

---

## Solution: Flat HTTP-Aware Exception Hierarchy

### `src/halo/exceptions.py`

```python
class HaloError(Exception):
    http_status: int = 500
    code: str = "INTERNAL_ERROR"
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

class NotFoundError(HaloError):          # 404, "NOT_FOUND"
class ConflictError(HaloError):          # 409, "CONFLICT"   — scheduling/state conflicts
class DuplicateError(HaloError):         # 409, "CONFLICT"   — unique constraint violations
class ForbiddenError(HaloError):         # 403, "FORBIDDEN"
class BadRequestError(HaloError):        # 400, "BAD_REQUEST"
class ServiceUnavailableError(HaloError): # 503, "SERVICE_UNAVAILABLE"
```

All subclasses set `http_status` and `code` as class variables.

### Exception Handler in `src/halo/api/app.py`

Register via `app.add_exception_handler(HaloError, _halo_error_handler)` inside `create_app()`.

The handler serializes to:
```json
{"code": "NOT_FOUND", "message": "Service 'abc' not found"}
```
using `ErrorDetail` from `halo.api.models.errors`.

---

## Domain Layer Migration

### Rename `ConflictError` Pydantic model

`src/halo/domain/appointments/models.py` currently defines:
```python
class ConflictError(BaseModel):
    conflicting_appointment: Appointment
    message: str
```

This is renamed to `AppointmentConflict`. The name `ConflictError` is freed for the new exception class.

### Service return types

`AppointmentService.create()`, `AppointmentService.update()`, `SmartBookingService.book_any()`, and `SmartBookingService.book_with_employee()` change from:
```python
async def create(...) -> Appointment | ConflictError:
    ...
    return ConflictError(conflicting_appointment=..., message="...")
```
to:
```python
async def create(...) -> Appointment:
    ...
    raise ConflictError("Time slot conflicts with existing appointment")
```

### ValueError → typed exception mapping

| Condition | Exception |
|-----------|-----------|
| Resource not found by ID | `NotFoundError` |
| Duplicate name / email / unique key | `DuplicateError` |
| Scheduling time conflict | `ConflictError` |
| Resource in wrong state (not draft, already cancelled, etc.) | `ConflictError` |
| Invalid input / business rule violation | `BadRequestError` |
| Pydantic model validators (`end_time < start_time`, `duration_minutes <= 0`) | `BadRequestError` |
| External service not configured / unavailable | `ServiceUnavailableError` |
| Access denied | `ForbiddenError` |

---

## API Layer Cleanup

### `src/halo/api/deps.py`
- Remove `raise_conflict()` and `raise_not_found()` helper functions.
- `verify_outlet_access()` raises `ForbiddenError` directly instead of `HTTPException`.

### Route handlers
- Remove all `try/except ValueError` blocks — exceptions propagate to the global handler.
- Remove all `isinstance(result, AppointmentConflict)` (formerly `ConflictError`) checks.
- Replace inline `raise HTTPException(status_code=4xx, ...)` with typed exception raises.
- Exception: auth 401 `HTTPException` raises in `auth.py` and `deps.py` remain (infrastructure concern, not domain errors).

### Consistency pass
- `admin_users.py`: switch from plain-string `detail` to typed exceptions.
- `chat.py`: switch from plain-string `detail` to typed exceptions.
- `templates.py`: switch from mixed patterns to typed exceptions.

---

## Agent Tools (`src/halo/agent/tools/booking.py`)

Change from:
```python
if isinstance(result, ConflictError):
    return f"Booking conflict: {result.message}"
```
to:
```python
try:
    result = await svc.create(...)
except ConflictError as e:
    return f"Booking conflict: {e.message}"
```

---

## Tests

- `pytest.raises(ValueError)` in unit and integration tests → `pytest.raises(NotFoundError)`, `pytest.raises(ConflictError)`, etc., matching the actual exception type.
- New `tests/unit/test_exceptions.py`: verifies `http_status` and `code` per class.
- New integration test in `tests/integration/test_exception_handler.py`: verifies the FastAPI handler returns correct JSON for `NotFoundError`, `ConflictError`, and `ForbiddenError`.

---

## What Stays Unchanged

- `ErrorDetail` in `src/halo/api/models/errors.py` — used by handler and OpenAPI schema annotations.
- Auth 401 raises in `deps.py` and `auth.py` routes — these are infrastructure, not domain errors.
- `slowapi` rate limit handler registration in `app.py`.
- Pydantic `RequestValidationError` handling (FastAPI default, 422).

---

## File Inventory

Files that change:

| File | Change |
|------|--------|
| `src/halo/exceptions.py` | **New** — defines hierarchy |
| `src/halo/api/app.py` | Register `HaloError` handler |
| `src/halo/domain/appointments/models.py` | Rename `ConflictError` → `AppointmentConflict` |
| `src/halo/domain/appointments/service.py` | Raise typed exceptions; drop union return |
| `src/halo/domain/appointments/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/smart_booking/service.py` | Raise typed exceptions; drop union return |
| `src/halo/domain/availability/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/availability/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/availability/models.py` | Pydantic validators → `BadRequestError` (raised in service) |
| `src/halo/domain/employees/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/employees/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/services/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/services/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/customers/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/customers/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/customers/merge_service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/outlets/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/outlets/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/auth/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/auth/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/blasts/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/blasts/_dispatch.py` | `ValueError` → typed exceptions |
| `src/halo/domain/chat/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/chat/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/leaves/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/leaves/dao.py` | `ValueError` → typed exceptions |
| `src/halo/domain/closures/service.py` | `ValueError` → typed exceptions |
| `src/halo/domain/templates/dao.py` | `ValueError` → typed exceptions |
| `src/halo/api/deps.py` | Remove helpers; update `verify_outlet_access` |
| `src/halo/api/routes/appointments.py` | Remove try/except, isinstance checks |
| `src/halo/api/routes/smart_booking.py` | Remove try/except, isinstance checks |
| `src/halo/api/routes/employees.py` | Remove try/except |
| `src/halo/api/routes/services.py` | Remove try/except, inline HTTPExceptions |
| `src/halo/api/routes/customers.py` | Remove try/except |
| `src/halo/api/routes/outlets.py` | Remove try/except |
| `src/halo/api/routes/auth.py` | Remove try/except (keep 401 raises) |
| `src/halo/api/routes/admin_users.py` | Replace plain-string HTTPExceptions |
| `src/halo/api/routes/chat.py` | Replace plain-string HTTPExceptions |
| `src/halo/api/routes/templates.py` | Replace mixed HTTPExceptions |
| `src/halo/api/routes/blasts.py` | Remove message-text inspection |
| `src/halo/agent/tools/booking.py` | `isinstance` → `except ConflictError` |
| `tests/unit/test_exceptions.py` | **New** |
| `tests/integration/test_exception_handler.py` | **New** |
| `tests/` (various) | `pytest.raises(ValueError)` → typed |
