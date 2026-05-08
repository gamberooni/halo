## ADDED Requirements

### Requirement: CustomerDAO supports search by name with case-insensitive partial matching
`CustomerDAO` SHALL provide a `search_by_name(query: str) -> list[Customer]` method that performs an ILIKE search (`WHERE name ILIKE '%query%'`) on active customers, ordered by name. Results SHALL be limited to 20 rows to prevent overwhelming the agent context window.

#### Scenario: Partial name match returns matching customers
- **WHEN** `search_by_name("john")` is called and customers "John Smith" and "John Doe" exist
- **THEN** both customers are returned, ordered alphabetically

#### Scenario: No match returns empty list
- **WHEN** `search_by_name("xyzabc")` is called with no matching names
- **THEN** an empty list is returned

#### Scenario: Inactive customers are excluded
- **WHEN** `search_by_name("john")` is called and the only match is an inactive customer
- **THEN** an empty list is returned

### Requirement: CustomerDAO supports search by phone number
`CustomerDAO` SHALL provide a `search_by_phone(phone: str) -> list[Customer]` method that performs an exact match on the phone column, using the new DB index. Only active customers SHALL be returned.

#### Scenario: Phone match returns customer
- **WHEN** `search_by_phone("5551234")` is called and an active customer with that phone exists
- **THEN** that customer is returned

#### Scenario: Phone no match returns empty list
- **WHEN** `search_by_phone("0000000")` is called with no matching phone
- **THEN** an empty list is returned

### Requirement: CustomerDAO supports lookup by platform identity
`CustomerDAO` SHALL provide a `get_by_platform_id(platform: str, platform_id: str) -> Customer | None` method that queries the appropriate column based on platform: `whatsapp_id` for "whatsapp", `messenger_id` for "messenger", `instagram_id` for "instagram". The lookup SHALL be an exact match. Active status SHALL NOT be checked (platform IDs must resolve regardless).

#### Scenario: WhatsApp lookup finds customer
- **WHEN** `get_by_platform_id("whatsapp", "551234567890")` is called and a customer with `whatsapp_id = "551234567890"` exists
- **THEN** that customer is returned

#### Scenario: Platform lookup miss returns None
- **WHEN** `get_by_platform_id("messenger", "unknown_id")` is called with no match
- **THEN** `None` is returned

### Requirement: Agent has search_customers tool for disambiguation
The system SHALL register a `search_customers` tool on the agent that accepts `query: str`. The tool SHALL search by: name (ILIKE), email (exact), and phone (exact). Results SHALL be deduplicated (same customer matched by multiple fields appears once). If 1 result, return the customer details. If 0 results, return a not-found message. If 2+ results, return a list of customers with distinguishing fields (name, email, phone) for the agent to disambiguate conversationally.

#### Scenario: Agent searches and finds one match
- **WHEN** the agent calls `search_customers(query="john@gmail.com")` and one customer matches by email
- **THEN** the tool returns that customer's details for the agent to use

#### Scenario: Agent searches and finds multiple matches
- **WHEN** the agent calls `search_customers(query="John")` and two customers named "John Smith" and "John Doe" match
- **THEN** the tool returns both with their emails and phone numbers; the agent asks the user "I found two Johns — are you john.smith@gmail.com or john.doe@outlook.com?"

#### Scenario: Agent searches and finds nothing
- **WHEN** the agent calls `search_customers(query="Zaphod Beeblebrox")` and no customers match
- **THEN** the tool returns a not-found message; the agent continues collecting customer info for creation

### Requirement: Admin API supports customer search endpoint
The system SHALL provide a `GET /customers?search=<query>` endpoint that combines name (ILIKE), email (exact), and phone (exact) search. Results SHALL include the primary resolution status (whether the customer is a primary, an alias linked to another primary, or unlinked). Linked customers SHALL show `linked_to: {primary_id, primary_name}` in the response.

#### Scenario: Admin searches by partial name
- **WHEN** `GET /customers?search=john` is called
- **THEN** all customers with "john" in their name are returned with their link status

#### Scenario: Admin search includes linked indicator
- **WHEN** customer B is linked to primary A and `GET /customers?search=<B's name>` is called
- **THEN** B appears in results with `linked_to: {id: A.id, name: A.name}`
