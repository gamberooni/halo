## MODIFIED Requirements

### Requirement: Agent is configured using Pydantic AI Agent class
The system SHALL define a Pydantic AI `Agent` instance with: model provider, system instructions, a `deps_type` of `BookingDeps`, and tool functions registered via `@agent.tool`. The agent handles the agentic loop (reasoning, tool calling, response generation) automatically.

The `create_agent()` factory function SHALL be `async` and SHALL accept `shop_name: str`, `today_date: str`, `timezone: str`, `dry_run: bool = False`, and `session: AsyncSession` parameters in addition to model configuration. It SHALL load prompt content by calling `load_prompt(name, session)`, which queries the `prompt_templates` table for the active version and falls back to the corresponding `.md` file if no active DB row exists. The interpolated instructions SHALL be constructed from the loaded content at construction time.

#### Scenario: Agent configuration at startup
- **WHEN** the application starts
- **THEN** a Pydantic AI Agent is created with the configured model, booking-specific instructions loaded from the active DB prompt version (or `.md` fallback), including shop name, current date, and timezone, with all tool functions registered

#### Scenario: Agent constructed with contextual instructions
- **WHEN** `await create_agent(shop_name="Glow Spa", today_date="Monday, April 28, 2026", timezone="Asia/Kuala_Lumpur", session=session, ...)` is called
- **THEN** the resulting agent's system instructions contain "Glow Spa", "Monday, April 28, 2026", and "Asia/Kuala_Lumpur"

#### Scenario: DB prompt used when active row exists
- **WHEN** an active `prompt_templates` row exists for `name="system"`
- **THEN** `load_prompt("system", session)` returns that row's `content` field, not the contents of `system.md`

#### Scenario: File fallback used when no DB row
- **WHEN** no active `prompt_templates` row exists for a given prompt name
- **THEN** `load_prompt(name, session)` returns the contents of the corresponding `.md` file and the agent is created successfully
