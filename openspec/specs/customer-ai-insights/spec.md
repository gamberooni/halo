## ADDED Requirements

### Requirement: CustomerAIInsights entity caches AI-generated customer insights
The system SHALL define a `CustomerAIInsights` Pydantic `BaseModel` in `booking_agent.domain.customers.models` (or a dedicated module) with fields: `id: str`, `customer_id: str`, `insights: dict` (JSON), `generated_at: datetime`, `created_at: datetime`, `updated_at: datetime`. The `insights` dict SHALL contain the following keys (all strings or lists of strings): `visit_frequency`, `preferred_services`, `preferred_employee`, `preferred_time_slots`, `cancellation_rate`, `pain_points`, `booking_lead_time`, `no_show_count`, `lifetime_value`. The model SHALL expose a `new(customer_id, insights)` classmethod.

#### Scenario: Create insights
- **WHEN** `CustomerAIInsights.new("c1", {"visit_frequency": "12 visits", ...})` is called
- **THEN** an instance with unique id, the given insights, and `generated_at=now` is returned

### Requirement: CustomerAIInsightsDAO persists insight records
The system SHALL define a `CustomerAIInsightsDAO(@dataclass, session: AsyncSession)` with methods: `upsert(insights) -> CustomerAIInsights` (insert or update by `customer_id`), `get_by_customer(customer_id) -> CustomerAIInsights | None`.

#### Scenario: Upsert creates new insights
- **WHEN** no insights exist for customer "c1" and `upsert(insights)` is called
- **THEN** a new record is created

#### Scenario: Upsert replaces existing insights
- **WHEN** insights already exist for customer "c1" and `upsert(new_insights)` is called
- **THEN** the existing record is updated with new insights and `generated_at`

### Requirement: CustomerInsightsService generates hybrid AI insights
The system SHALL define a `CustomerInsightsService(@dataclass, session: AsyncSession)` in `booking_agent.domain.customers.insights` with methods: `generate_insights(customer_id) -> CustomerAIInsights`, `get_insights(customer_id) -> CustomerAIInsights | None`, `refresh_insights(customer_id) -> CustomerAIInsights`.

`generate_insights` SHALL use a hybrid approach:
1. **Statistical insights** (computed via SQLAlchemy queries against appointments, services, and employees tables):
   - `visit_frequency`: count of appointments in the last 3 months + total count
   - `preferred_services`: top 3 services by appointment count with counts
   - `preferred_employee`: most-booked employee with ratio
   - `preferred_time_slots`: most common time-of-day range from appointment start_times
   - `cancellation_rate`: percentage of cancelled appointments
   - `booking_lead_time`: average days between appointment creation and start_time
   - `no_show_count`: count of appointments where status indicates no-show
   - `lifetime_value`: sum of service prices for all confirmed appointments

2. **Chat-derived insights** (computed via Azure OpenAI LLM):
   - `pain_points`: list of health/skin concerns, frustrations, or recurring issues mentioned in the customer's chat messages. The LLM prompt SHALL be structured to extract factual observations only, not fabricate concerns.

The service SHALL combine both types into a single insights dict and persist via `CustomerAIInsightsDAO.upsert()`.

#### Scenario: Generate insights for customer with history
- **WHEN** `generate_insights("c1")` is called for a customer with 10 appointments and 3 chat conversations
- **THEN** insights are returned with all 9 categories populated, including pain points extracted from chat

#### Scenario: Generate insights for new customer
- **WHEN** `generate_insights("c2")` is called for a customer with no appointments and no chats
- **THEN** insights are returned with zero/default values for statistical fields and empty `pain_points`

#### Scenario: Refresh insights replaces cache
- **WHEN** `refresh_insights("c1")` is called and insights already exist
- **THEN** new insights are generated and the existing record is updated

### Requirement: Insights API endpoints support retrieval and refresh
The API SHALL expose:
- `GET /customers/{customer_id}/insights` — returns `CustomerInsightsOut(insights: dict, generated_at: datetime)` or 404 if none cached yet
- `POST /customers/{customer_id}/insights/refresh` — triggers regeneration and returns the new insights

#### Scenario: Get cached insights
- **WHEN** `GET /customers/c1/insights` is called and insights exist
- **THEN** the cached insights and `generated_at` timestamp are returned

#### Scenario: Get insights when none cached
- **WHEN** `GET /customers/c1/insights` is called and no insights exist
- **THEN** 404 is returned

#### Scenario: Refresh insights
- **WHEN** `POST /customers/c1/insights/refresh` is called
- **THEN** insights are regenerated and the new insights are returned

### Requirement: Insights auto-regenerate on chat resolution
The `POST /chat/conversations/{id}/resolve` endpoint SHALL, after successfully resolving a conversation, trigger async regeneration of the associated customer's AI insights via `asyncio.create_task()`. The resolve response SHALL NOT be blocked by insight generation.

#### Scenario: Resolve triggers insight regeneration
- **WHEN** a conversation for customer "c1" is resolved
- **THEN** `CustomerInsightsService.refresh_insights("c1")` is called in the background
- **AND** the resolve response is returned immediately without waiting for insight generation
