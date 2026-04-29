## ADDED Requirements

### Requirement: System prompt includes shop identity and persona
The system SHALL inject a `shop_name` parameter into `create_agent()`. The resulting system instructions SHALL address the agent by the shop name (e.g. "You are the booking assistant for Glow Spa") so the agent can identify itself to customers and maintain a consistent persona throughout the conversation.

#### Scenario: Agent introduces itself with shop name
- **WHEN** a customer asks "Who am I speaking to?"
- **THEN** the agent responds using the configured shop name, not a generic description

#### Scenario: Agent greets with shop name
- **WHEN** a new conversation begins and the customer says "Hello"
- **THEN** the agent's greeting includes the shop name

### Requirement: System prompt includes today's date
The system SHALL inject the current date (formatted as a human-readable string, e.g. "Monday, April 28, 2026") into `create_agent()` via a `today_date` parameter. The system instructions SHALL state the current date explicitly so the LLM can resolve relative expressions ("tomorrow", "next Friday") without asking the customer for date clarification.

#### Scenario: Agent resolves "tomorrow" without asking
- **WHEN** a customer says "I'd like to book a facial tomorrow"
- **THEN** the agent resolves "tomorrow" to the correct calendar date using the injected date, without asking the customer what date they mean

#### Scenario: Agent resolves "next Monday" without asking
- **WHEN** a customer says "Do you have anything available next Monday?"
- **THEN** the agent correctly identifies the next Monday's date from the injected current date

### Requirement: System prompt includes the shop's configured timezone
The system SHALL inject the shop's configured timezone (e.g. "Asia/Kuala_Lumpur") into the system prompt at `create_agent()` time. The instructions SHALL state the shop's operating timezone explicitly so the LLM uses it for all date/time operations without asking the customer to specify a timezone.

#### Scenario: Agent does not ask customer for timezone
- **WHEN** a customer says "Book me a Classic Facial at 10am on Friday"
- **THEN** the agent books using the shop's configured timezone without asking "What timezone are you in?"

### Requirement: System prompt guides services-discovery flow
The system instructions SHALL direct the agent to call `_list_services` first when a customer makes a general enquiry about available services (e.g. "What do you offer?" or "What treatments do you have?"), and to present the results as a bullet-point list.

#### Scenario: General service enquiry triggers list_services
- **WHEN** a customer asks "What services do you offer?"
- **THEN** the agent calls `_list_services` and presents the results as a formatted bullet-point list with service name and duration

#### Scenario: Services listed with bullet-point formatting
- **WHEN** the agent presents available services
- **THEN** each service appears on its own bullet point, including name and duration in minutes

### Requirement: Dry-run context is only included when dry-run mode is active
The system instructions SHALL conditionally include the dry-run explanation section only when `dry_run=True` is passed to `create_agent()`. When `dry_run=False` (the default), no mention of dry-run behaviour SHALL appear in the prompt.

#### Scenario: Dry-run section absent in normal mode
- **WHEN** `create_agent()` is called without `dry_run=True`
- **THEN** the system instructions contain no reference to "dry run" or preview behaviour

#### Scenario: Dry-run section present in dry-run mode
- **WHEN** `create_agent()` is called with `dry_run=True`
- **THEN** the system instructions explain that operations are previewed and no changes are persisted

### Requirement: System prompt does not expose internal admin actions to customers
The system instructions SHALL NOT list employee creation, service creation, or any other administrative actions in the customer-facing action list. Administrative tool functions (create_employee, create_service) MAY remain registered on the agent but SHALL NOT be described in the customer-facing prompt section.

#### Scenario: Customer conversation does not reference admin tools
- **WHEN** a customer interacts with the booking assistant
- **THEN** the agent never mentions creating employees, creating services, or managing staff in its responses
