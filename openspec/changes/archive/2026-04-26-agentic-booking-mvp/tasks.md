## 1. Project Setup

- [x] 1.1 Add `pydantic-ai` and `pyyaml` dependencies to `pyproject.toml`
- [x] 1.2 Create module directory structure: `calendar/`, `cli/`, `storage/` under `src/booking_agent/`
- [x] 1.3 Create `src/booking_agent/models.py` with `Appointment` and `AvailabilityRule` dataclasses
- [x] 1.4 Create `src/booking_agent/deps.py` with `BookingDeps` dataclass (storage repos + `dry_run: bool` + timezone)
- [x] 1.5 Add CLI entry point in `pyproject.toml` (`booking-agent` console script pointing to `booking_agent.cli.main`)

## 2. Data Persistence

- [x] 2.1 Implement SQLite schema initialization — `appointments` and `availability_rules` tables with specified columns
- [x] 2.2 Implement `AppointmentRepository` with `create`, `get_by_id`, `list_by_date_range`, `update`, and `cancel` methods
- [x] 2.3 Implement `AvailabilityRuleRepository` with `create`, `list_all`, `get_by_day_of_week`, and `delete` methods
- [x] 2.4 Add tests for repository operations (create, retrieve, list by range, cancel, conflict-free creation)

## 3. Calendar Management

- [x] 3.1 Implement appointment creation with conflict detection — reject if time range overlaps any confirmed appointment
- [x] 3.2 Implement appointment cancellation — set status to "cancelled", return error if already cancelled
- [x] 3.3 Implement appointment listing by date range, ordered by start_time ascending
- [x] 3.4 Implement availability checking — given a date and availability rules, return free time slots excluding confirmed appointments
- [x] 3.5 Implement availability rule management — create, list, query by day_of_week, and delete rules
- [x] 3.6 Add dry run support to mutation operations — create_appointment and cancel_appointment accept a `dry_run` flag and return preview descriptions without persisting when True
- [x] 3.7 Add tests for conflict detection (overlapping, adjacent, no conflict), availability slot calculation, and dry run previews

## 4. Agent Setup (Pydantic AI)

- [x] 4.1 Create `src/booking_agent/agent.py` — instantiate Pydantic AI `Agent` with model string, `deps_type=BookingDeps`, and system instructions
- [x] 4.2 Implement date/time expression resolver — handle "today", "tomorrow", "next <weekday>", time expressions ("3pm", "14:00", "noon") using current date and configured timezone
- [x] 4.3 Register `check_availability` tool — decorated with `@agent.tool`, calls calendar module, accepts date and optional duration
- [x] 4.4 Register `create_appointment` tool — accepts title, start_time, end_time, optional description; checks `ctx.deps.dry_run` for preview mode; performs conflict detection via calendar module
- [x] 4.5 Register `cancel_appointment` tool — accepts appointment id; checks `ctx.deps.dry_run` for preview mode
- [x] 4.6 Register `list_appointments` tool — accepts optional date range, returns formatted appointment list
- [x] 4.7 Register `get_availability_rules` tool — returns current availability rules
- [x] 4.8 Write system instructions covering: agent role, available actions, ISO 8601 date/time format, timezone awareness, clarifying question guidance, and dry run behavior explanation

## 5. CLI Interface

- [x] 5.1 Implement config file loading — support `config.yaml` and `config.json`, with `--config` override, and `OPENAI_API_KEY` env var fallback
- [x] 5.2 Implement interactive REPL — prompt loop, call `agent.run_sync()`, pass `message_history` between turns, display response, handle "exit" / Ctrl+D
- [x] 5.3 Implement `--message` / `-m` one-shot mode — single message, print response, exit
- [x] 5.4 Implement `--dry-run` flag — sets `dry_run=True` in `BookingDeps`, shows dry run notice in banner
- [x] 5.5 Implement startup banner showing agent name, timezone, model, and dry run status
- [x] 5.6 Implement formatted table display for appointment lists (date, time, title, status columns)
- [x] 5.7 Handle missing config gracefully with helpful error message

## 6. Integration & Polish

- [x] 6.1 Wire all modules in CLI entry point — config → storage → deps → agent → REPL
- [x] 6.2 Create a sample `config.yaml` with documented fields (model, timezone, db_path, api_key env var name)
- [x] 6.3 End-to-end manual test: start CLI, add availability rule, book appointment (verify dry run mode), list appointments, cancel appointment, verify data persists across restarts
