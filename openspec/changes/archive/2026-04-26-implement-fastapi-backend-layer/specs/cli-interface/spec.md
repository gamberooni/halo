## ADDED Requirements

### Requirement: CLI provides a `serve` subcommand to start the HTTP server
The system SHALL add a `serve` subcommand to the `booking-agent` CLI that starts the FastAPI HTTP server using uvicorn. The command SHALL accept `--host` (default `0.0.0.0`) and `--port` (default `8000`) options.

#### Scenario: Start server with defaults
- **WHEN** the user runs `booking-agent serve`
- **THEN** uvicorn starts serving the FastAPI application on `0.0.0.0:8000` and logs the address

#### Scenario: Start server on custom port
- **WHEN** the user runs `booking-agent serve --port 9000`
- **THEN** uvicorn starts on port 9000

#### Scenario: Serve command is listed in CLI help
- **WHEN** the user runs `booking-agent --help`
- **THEN** `serve` is listed as an available command alongside the existing REPL and seed commands
