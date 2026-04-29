## ADDED Requirements

### Requirement: CLI provides a read-eval-print loop for agent interaction
The system SHALL present an interactive REPL that prompts for user input, sends it to the agent via `agent.run_sync()`, displays the agent's response, and continues until the user types an exit command.

#### Scenario: User starts and exits the CLI
- **WHEN** user runs the CLI entry point
- **THEN** a prompt appears (e.g., `> `), the user can type messages, see responses, and type "exit" or Ctrl+D to quit

### Requirement: CLI displays appointment data in formatted output
When the agent's response includes appointment details (from listing or booking), the CLI SHALL render them in a human-readable table format with columns for date, time, title, and status.

#### Scenario: Listing appointments
- **WHEN** the agent returns a list of appointments
- **THEN** the CLI displays them as a formatted table, one row per appointment

### Requirement: CLI accepts a single message via command-line argument
The system SHALL support a `--message` / `-m` flag that sends a single message to the agent, prints the response, and exits (non-interactive mode).

#### Scenario: One-shot query
- **WHEN** user runs `booking-agent -m "what's available tomorrow?"`
- **THEN** the agent processes the message, prints the response, and exits

### Requirement: CLI loads configuration from a config file
The system SHALL look for a `config.yaml` or `config.json` in the current directory (or a path specified via `--config`) containing: LLM API key reference, model name, timezone, and database path.

#### Scenario: Config file present
- **WHEN** a config file exists with timezone "America/New_York" and model "openai:gpt-4o-mini"
- **THEN** the CLI initializes the agent with those settings

#### Scenario: Config file missing
- **WHEN** no config file is found and no `--config` is provided
- **THEN** the CLI prints an error message explaining how to create one and exits

### Requirement: CLI shows a startup banner with session info
The system SHALL display a brief banner on startup showing the agent name, configured timezone, model, and dry run status if active.

#### Scenario: Normal startup
- **WHEN** the CLI starts successfully
- **THEN** a banner is printed: "Booking Agent | Timezone: America/New_York | Model: openai:gpt-4o-mini"

#### Scenario: Dry run startup
- **WHEN** the CLI starts with `--dry-run`
- **THEN** the banner includes "DRY RUN MODE — changes will not be persisted"

### Requirement: CLI supports --dry-run flag
The system SHALL accept a `--dry-run` flag that sets `dry_run=True` in the `BookingDeps` passed to all agent runs. When active, mutation tool functions SHALL return preview descriptions without persisting changes. All dry run responses SHALL be prefixed with "DRY RUN — no changes were made".

#### Scenario: Dry run booking
- **WHEN** user runs `booking-agent --dry-run` and asks to "book a meeting tomorrow at 2pm"
- **THEN** the agent shows what it would book (title, time, duration) but does not persist the appointment, and the response includes a dry run disclaimer

#### Scenario: Dry run cancellation
- **WHEN** user runs `booking-agent --dry-run` and asks to cancel an appointment
- **THEN** the agent shows which appointment it would cancel but does not change its status

#### Scenario: Dry run with read-only operations
- **WHEN** user runs `booking-agent --dry-run` and asks "what's available tomorrow?"
- **THEN** the agent checks and returns availability normally (read-only operations are unaffected by dry run)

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
