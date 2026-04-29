## Why

Booking appointments is a repetitive, time-consuming task that requires back-and-forth communication to find mutually agreeable times. An AI agent that can autonomously handle appointment scheduling — understanding natural language requests, checking availability, proposing times, and confirming bookings — eliminates this friction and frees up human time. Building this as an MVP now lets us validate the agentic approach with a focused, real-world use case.

## What Changes

- Add an agentic AI system that accepts natural language booking requests via a conversational interface
- Add calendar availability checking against a managed schedule
- Add appointment creation, modification, and cancellation through agent-driven interactions
- Add a CLI interface as the initial user-facing entry point for interacting with the agent
- Add persistent storage for appointments and availability rules

## Capabilities

### New Capabilities

- `agent-core`: Core agentic loop — receives user messages, reasons about intent, orchestrates tool calls, and returns responses. Handles multi-turn conversations and maintains context.
- `calendar-management`: Manages availability rules, checks time slots, creates/updates/cancels appointments. Owns the schedule data model and conflict detection.
- `booking-conversation`: Natural language understanding for booking intents — parse requests like "schedule a meeting next Tuesday at 3pm", "cancel my dentist appointment", "what's available this week?". Maps to structured actions.
- `cli-interface`: Command-line interface for interacting with the booking agent. Handles input/output, session management, and display of appointment data.
- `data-persistence`: Storage layer for appointments, availability rules, and conversation history. Provides a repository interface for other capabilities.

### Modified Capabilities

_(None — this is a new project)_

## Impact

- **New Python package**: `booking-agent` (src layout, already scaffolded)
- **Dependencies**: LLM provider SDK (e.g., OpenAI or Anthropic), date/time handling, data storage (SQLite via stdlib or similar)
- **No existing code affected** — greenfield implementation
- **APIs**: Internal only for MVP (no external HTTP API in scope)
- **Files**: New modules under `src/booking_agent/` for each capability
