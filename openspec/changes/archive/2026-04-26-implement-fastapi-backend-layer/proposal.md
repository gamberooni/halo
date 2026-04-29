## Why

The booking agent currently only exposes functionality through an interactive CLI, making it inaccessible to external systems, UIs, or automation pipelines. Adding a FastAPI HTTP layer exposes the same booking capabilities as a REST API, enabling programmatic access without the agent loop for clients that don't need conversational AI.

## What Changes

- Add a FastAPI application as an alternative entrypoint alongside the existing CLI
- Introduce HTTP route handlers for all booking operations: create appointment, cancel appointment, list appointments, check availability, and manage availability rules
- Add Pydantic request/response models (DTOs) for all API operations
- Add a service layer between routes and repositories following the routes → service → DAO pattern from project guidelines
- Introduce a new `booking-agent serve` CLI command to start the HTTP server
- Existing CLI, agent loop, and storage layer remain unchanged — the HTTP layer reuses existing repositories and calendar business logic

## Capabilities

### New Capabilities
- `http-api`: FastAPI application with route handlers for all booking operations, OpenAPI docs, and CORS configuration
- `api-request-response-models`: Pydantic DTOs for HTTP request/response payloads (distinct from internal domain models)
- `booking-service`: Service layer that wraps calendar business logic for use by both HTTP routes and (optionally) other consumers; follows the routes → service → DAO pattern

### Modified Capabilities
- `cli-interface`: A new `serve` subcommand is added to start the FastAPI HTTP server (new behaviour on an existing capability)
- `data-persistence`: No requirement changes — storage layer is reused as-is

## Impact

- **New dependencies**: `fastapi`, `uvicorn[standard]` added to `pyproject.toml`
- **New modules**: `src/booking_agent/api/` package (routes, DTOs, app factory), `src/booking_agent/service/` package
- **Existing code untouched**: `agent.py`, `calendar/`, `storage/`, `cli/main.py` — no modifications required
- **Entry point**: New `booking-agent serve` command registered in `pyproject.toml` scripts
- **Database**: Same PostgreSQL instance; no schema changes
