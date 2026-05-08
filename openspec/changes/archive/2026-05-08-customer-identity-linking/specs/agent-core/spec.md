## ADDED Requirements

### Requirement: Agent has search_customers tool for disambiguation
The system SHALL register a `search_customers` tool on the Pydantic AI agent. The tool SHALL accept `query: str` and search customers by name (ILIKE), email (exact), and phone (exact). Internal IDs SHALL be included in a `[DATA]` section per the existing tool output convention. Results SHALL be deduplicated. If 1 result is found, return the single customer. If 0 results, return a not-found message. If 2+ results, return a list with distinguishing fields (name, email, phone) for the agent to disambiguate conversationally.

#### Scenario: Single match by email
- **WHEN** the agent calls `search_customers(query="bob@example.com")` and one customer matches
- **THEN** the tool returns that customer's details with `[DATA] id: <uuid>` for subsequent tool calls

#### Scenario: Multiple matches by name
- **WHEN** the agent calls `search_customers(query="John")` and two customers match
- **THEN** the tool returns both customers with their distinguishing fields; the agent asks the user which John they are

#### Scenario: No matches
- **WHEN** the agent calls `search_customers(query="Zaphod")` and no customers match
- **THEN** the tool returns a not-found message; the agent proceeds to collect information for new customer creation

#### Scenario: Tool does not expose IDs to customer in display text
- **WHEN** the tool returns a single match
- **THEN** the display text contains the customer's name, email, and phone (if set), but the UUID is only in the `[DATA]` section

### Requirement: Agent has flag_duplicate tool for suggesting merges
The system SHALL register a `flag_duplicate` tool on the Pydantic AI agent. The tool SHALL accept `primary_id: str` and `suspected_id: str`. It SHALL store a suggested merge entry with `source = "agent-conversation"` and return a confirmation message. The agent SHALL use this tool when it detects that two customer records likely represent the same person (e.g., customer says "oh I think I used my work email last time").

#### Scenario: Agent flags suspected duplicate
- **WHEN** the agent calls `flag_duplicate(primary_id="uuid-a", suspected_id="uuid-b")`
- **THEN** a suggestion is stored and the tool returns a confirmation that the admin will review it

#### Scenario: Duplicate flag does not modify customer records
- **WHEN** `flag_duplicate` is called
- **THEN** no `customer_links` row is created — only a suggestion entry is stored for admin review

### Requirement: BookingDeps exposes services needed for customer search and linking
`BookingDeps` SHALL include `customer_service: CustomerService` for the `search_customers` and `flag_duplicate` tools. The session SHALL be available via `ctx.deps.session` for constructing `CustomerDAO` and `CustomerLinkDAO` as needed.

#### Scenario: search_customers tool accesses customer service
- **WHEN** the `search_customers` tool is invoked
- **THEN** it constructs `CustomerService(session=ctx.deps.session)` and calls search methods on it
