## Context

This is a greenfield Python 3.12 project — `booking-agent` — with an empty `src/booking_agent/` package. No existing code, no existing specs, no dependencies yet. The goal is to build an MVP agentic system that handles appointment scheduling through natural language conversation via a CLI.

The system uses **Pydantic AI** (`pydantic-ai` v1.87+) as the agent framework, which provides the agentic loop, tool schema generation, parameter validation, and conversation history management out of the box. Our code focuses on domain logic: calendar management, storage, CLI, and tool function implementations.

## Goals / Non-Goals

**Goals:**
- Functional end-to-end booking flow: user says what they want, agent handles it
- Multi-turn conversations with context retention within a session
- Persistent storage of appointments and availability rules across sessions
- Clean module boundaries that map to capabilities
- Simple CLI that demonstrates the agent's value without UI complexity
- Dry run mode for previewing mutations before committing

**Non-Goals:**
- External calendar integration (Google Calendar, CalDAV, etc.) — future phase
- Multi-user support or authentication — MVP is single-user
- Web UI or HTTP API — CLI only for now
- Recurring appointment patterns — simple single appointments only
- Email/notification reminders

## Decisions

### 1. Agent Framework: Pydantic AI (`pydantic-ai`)

**Choice**: Use Pydantic AI as the agent framework with OpenAI as the default model provider (configurable to any supported provider).
**Rationale**: Pydantic AI is production-stable (v1.87), model-agnostic, and provides the full agentic loop, tool schema auto-generation from Python type hints, Pydantic-powered parameter validation, dependency injection, and built-in message history. It eliminates the need for a custom ReAct loop, manual tool schema JSON definitions, and custom validation logic — roughly 40% of the originally planned code.
**Alternatives considered**: OpenAI Agents SDK (OpenAI-only, less Pythonic), raw `openai` SDK (too much boilerplate for tool calling, no built-in agent loop), LangChain (heavy abstraction, poor type safety).

### 2. Tool Registration: `@agent.tool` decorator with dependency injection

**Choice**: Use Pydantic AI's `@agent.tool` decorator to register tool functions. Parameters become the tool schema via Python type hints. A `RunContext` carrying a `BookingDeps` dataclass provides access to storage and dry run state.
**Rationale**: Eliminates manual JSON schema definitions. Pydantic validates tool arguments automatically and feeds errors back to the LLM for self-correction. Dependency injection gives tools type-safe access to storage and config without globals.
**Alternatives considered**: Manual OpenAI function-calling JSON schemas (verbose, error-prone), LangChain tools (less type-safe).

### 3. Data Storage: SQLite via stdlib `sqlite3`

**Choice**: Use SQLite with a simple repository pattern.
**Rationale**: Zero-config, stdlib, file-based, good enough for MVP. Repository interfaces keep storage details behind abstractions so we can swap to Postgres/etc. later without touching business logic.
**Alternatives considered**: JSON files (no querying), SQLAlchemy (unnecessary ORM overhead for MVP).

### 4. Package Structure: Simplified for Pydantic AI

**Choice**: Map capabilities to Python modules under `src/booking_agent/`:
```
src/booking_agent/
├── __init__.py
├── agent.py         # Pydantic AI Agent config, tool registrations
├── calendar/        # calendar-management (conflict detection, availability logic)
├── cli/             # cli-interface (REPL, config, dry run flag)
├── storage/         # data-persistence (SQLite repositories)
├── deps.py          # BookingDeps dataclass (dependency injection container)
└── models.py        # shared data models (Appointment, AvailabilityRule)
```
**Rationale**: No separate `agent/` package needed — the Pydantic AI Agent is configured in a single file. No `conversation/` package needed — tool schemas are auto-generated from decorated functions, and the system prompt is an `instructions` parameter. This reduces the module count from 5 to 4 focused domains.

### 5. Conversation History: Pydantic AI built-in message history

**Choice**: Use Pydantic AI's built-in message history management via the `message_history` parameter on `agent.run()`.
**Rationale**: The SDK handles accumulating and formatting messages for each LLM call. We pass the history from the previous run's result into the next run, giving us multi-turn context for free.
**Alternatives considered**: Custom in-memory message list (reinventing what the SDK does), SQLite-backed sessions (overkill for MVP).

### 6. Dry Run Mode: Dependency injection flag

**Choice**: Add a `dry_run: bool` field to the `BookingDeps` dataclass. When `True`, mutation tool functions (create_appointment, cancel_appointment) return preview descriptions of what they would do without persisting. Read-only tools (check_availability, list_appointments) operate normally.
**Rationale**: Clean separation — tool functions check `ctx.deps.dry_run` to decide behavior. No separate code paths or mock layers needed. The CLI `--dry-run` flag simply sets this field in the deps.
**Alternatives considered**: Separate "preview" tools (doubles the tool count, confuses the LLM), wrapping tools with a guardrail (more complex for MVP).

## Risks / Trade-offs

- **Pydantic AI maturity** → v1.87 is production-stable with frequent releases, but breaking changes are possible. Mitigation: pin the version in requirements, upgrade deliberately.
- **LLM cost and latency** → Each turn is an API call. Mitigation: keep prompts lean, use a cost-effective model like gpt-4o-mini.
- **SQLite concurrency** → Not a concern for single-user CLI MVP, but the repository interface makes it swappable later.
- **No external calendar sync** → User must manage appointments through the agent only. Mitigation: clear scope communication; this is explicitly a non-goal.
- **Timezone handling** → Natural language time references are ambiguous ("next Tuesday at 3pm"). Mitigation: assume local timezone, make it configurable in a config file.
- **Dry run UX clarity** → Users might not realize their actions weren't persisted. Mitigation: dry run responses SHALL clearly state "DRY RUN — no changes were made" prefixes.

## Open Questions

- What LLM model tier to target for cost/performance balance? (Decide during implementation — start with gpt-4o-mini, adjust based on tool calling accuracy)
