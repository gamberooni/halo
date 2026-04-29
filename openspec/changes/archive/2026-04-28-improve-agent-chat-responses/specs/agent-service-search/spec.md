## ADDED Requirements

### Requirement: Agent supports fuzzy service name search
The system SHALL expose a `_search_service(name: str)` tool function registered on the booking agent. The tool SHALL perform a case-insensitive partial-match search against service names using the `ServiceDAO.search_by_name()` method. It SHALL return a list of matching services (name, duration, and full ID) so the LLM can identify the correct service for subsequent booking or availability calls. If no services match, the tool SHALL return a message indicating no matches and suggest the customer describe the service differently.

#### Scenario: Partial name matches multiple services
- **WHEN** the agent calls `_search_service("facial")`
- **THEN** all services whose names contain "facial" (case-insensitive) are returned with their names, durations, and IDs

#### Scenario: Partial name matches single service
- **WHEN** the agent calls `_search_service("deep tissue")`
- **THEN** the matching service (e.g. "Deep Tissue Massage") is returned with its full ID

#### Scenario: No match returns helpful message
- **WHEN** the agent calls `_search_service("xyz")` and no service names contain "xyz"
- **THEN** the tool returns a message stating no matching services were found

#### Scenario: Customer uses informal name
- **WHEN** a customer says "I'd like to book a facial"
- **THEN** the agent calls `_search_service("facial")` to resolve the service, then proceeds with the booking flow using the returned service ID

### Requirement: ServiceDAO supports name-based search
The system SHALL add a `search_by_name(query: str) -> list[Service]` method to `ServiceDAO`. The method SHALL use a SQL `ILIKE '%query%'` predicate against the `services.name` column, filtering to active services only, and return results ordered by name. No third-party extensions (e.g. pg_trgm) are required.

#### Scenario: Case-insensitive match
- **WHEN** `search_by_name("FACIAL")` is called and the DB contains "Classic Facial" and "Hydra Facial"
- **THEN** both services are returned regardless of case

#### Scenario: Inactive services excluded
- **WHEN** a service matching the query exists but `is_active=False`
- **THEN** it is NOT returned by `search_by_name`
