## 1. Dependencies & Project Setup

- [x] 1.1 Add `fastapi` and `uvicorn[standard]` to `[project.dependencies]` in `pyproject.toml`
- [x] 1.2 Add `httpx` to `[dependency-groups.dev]` in `pyproject.toml` (for integration tests via `AsyncClient`)
- [x] 1.3 Run `uv sync --group dev` and confirm lockfile updates
- [x] 1.4 Create package skeleton: `src/booking_agent/api/__init__.py`, `src/booking_agent/api/models/__init__.py`, `src/booking_agent/api/routes/__init__.py`

## 2. Request / Response DTOs

- [x] 2.1 Implement `AppointmentCreate` in `src/booking_agent/api/models/appointments.py` with `title`, `start_time`, `end_time`, `description` fields and an `end_after_start` model validator
- [x] 2.2 Implement `AppointmentOut` in `src/booking_agent/api/models/appointments.py` with all domain fields plus `dry_run: bool = False` and a `from_domain` classmethod
- [x] 2.3 Implement `AppointmentListOut` in `src/booking_agent/api/models/appointments.py` with `appointments: list[AppointmentOut]`
- [x] 2.4 Implement `AvailabilityRuleCreate` in `src/booking_agent/api/models/availability.py` with `day_of_week` (0–6 validated), `start_time` and `end_time` (HH:MM validated), and `end_after_start` validator
- [x] 2.5 Implement `AvailabilityRuleOut` in `src/booking_agent/api/models/availability.py` with a `from_domain` classmethod
- [x] 2.6 Implement `SlotOut` in `src/booking_agent/api/models/availability.py` with `start: datetime`, `end: datetime` and a `from_domain` classmethod
- [x] 2.7 Implement `ErrorDetail` in `src/booking_agent/api/models/errors.py` with `code: str` and `message: str`

## 3. FastAPI Dependencies

- [x] 3.1 Implement `get_db` async generator in `src/booking_agent/api/deps.py` that yields an `AsyncSession` using `Database` from `booking_agent.infrastructure.database`
- [x] 3.2 Implement `get_booking_service` `Depends` function that constructs `AppointmentService(session=session)` from `booking_agent.domain.appointments.service`
- [x] 3.3 Implement `get_availability_service` `Depends` function that constructs `AvailabilityService(session=session)` from `booking_agent.domain.availability.service`

## 4. Route Handlers

- [x] 4.1 Implement `POST /appointments` in `src/booking_agent/api/routes/appointments.py` — calls `AppointmentService.create`, returns 201 on success, 409 on `ConflictError`; returns 200 when `dry_run=true`
- [x] 4.2 Implement `GET /appointments` in `src/booking_agent/api/routes/appointments.py` — accepts `start_date` and `end_date` query params, returns `AppointmentListOut`
- [x] 4.3 Implement `DELETE /appointments/{id}` — calls `AppointmentService.cancel`, returns 200 on success, 404 on `ValueError`; returns 200 preview when `dry_run=true`
- [x] 4.4 Implement `GET /availability` in `src/booking_agent/api/routes/availability.py` — accepts `date` query param, returns `list[SlotOut]`
- [x] 4.5 Implement `GET /availability/rules` — returns `list[AvailabilityRuleOut]`
- [x] 4.6 Implement `POST /availability/rules` — calls `AvailabilityService.add_rule`, returns 201
- [x] 4.7 Implement `DELETE /availability/rules/{id}` — calls `AvailabilityService.delete_rule`, returns 204 on success, 404 when rule not found
- [x] 4.8 Confirm all route handlers translate domain exceptions to `HTTPException` using `ErrorDetail`; no business logic in handlers

## 5. App Factory & Lifespan

- [x] 5.1 Implement `create_app() -> FastAPI` in `src/booking_agent/api/app.py` with lifespan connecting/disconnecting `Database` from `booking_agent.infrastructure.database`, and including the appointments and availability routers
- [x] 5.2 Verify `/docs` and `/openapi.json` are reachable when the app is running

## 6. `serve` CLI Command

- [x] 6.1 Implement `serve` Click command in `src/booking_agent/cli/serve.py` with `--host` (default `0.0.0.0`) and `--port` (default `8000`) options calling `uvicorn.run(create_app(), ...)`
- [x] 6.2 Register `serve` command in the Click group in `src/booking_agent/cli/main.py`
- [x] 6.3 Verify `booking-agent --help` lists `serve` alongside existing commands

## 7. Integration Tests

- [x] 7.1 Create `tests/integration/test_appointments_api.py` with `AsyncClient` + `ASGITransport` fixture using a real test DB session
- [x] 7.2 Write test: `POST /appointments` happy path returns 201 with correct body
- [x] 7.3 Write test: `POST /appointments` conflict returns 409 with `CONFLICT` code
- [x] 7.4 Write test: `POST /appointments?dry_run=true` returns 200, no DB record created
- [x] 7.5 Write test: `GET /appointments` returns appointments in date range
- [x] 7.6 Write test: `DELETE /appointments/{id}` returns 200 with cancelled status
- [x] 7.7 Write test: `DELETE /appointments/{id}` with unknown id returns 404
- [x] 7.8 Create `tests/integration/test_availability_api.py`
- [x] 7.9 Write test: `GET /availability?date=...` returns correct slots
- [x] 7.10 Write test: `POST /availability/rules` creates rule, `GET /availability/rules` returns it
- [x] 7.11 Write test: `DELETE /availability/rules/{id}` returns 204; subsequent GET does not include rule
- [x] 7.12 Run full test suite with `uv run pytest` and confirm all pass
