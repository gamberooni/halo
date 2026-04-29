## 1. Database Migration

- [x] 1.1 Create Alembic migration: add `customer_notes` table (id VARCHAR PK, customer_id FK CASCADE, author_id FK SET NULL, content TEXT, created_at, updated_at)
- [x] 1.2 In same migration: add `customer_ai_insights` table (id VARCHAR PK, customer_id FK CASCADE UNIQUE, insights JSONB, generated_at, created_at, updated_at)
- [x] 1.3 In same migration: drop `notes` column from `customers` table
- [x] 1.4 Run `uv run alembic upgrade head` and verify migration applies cleanly

## 2. Backend: ORM Models

- [x] 2.1 Add `CustomerNote` ORM model to `src/booking_agent/infrastructure/orm.py` with `BaseEntityMixin`, mapped columns, and FK constraints
- [x] 2.2 Add `CustomerAIInsights` ORM model to `src/booking_agent/infrastructure/orm.py` with JSONB column for `insights`

## 3. Backend: Domain Models

- [x] 3.1 Add `CustomerNote` Pydantic `BaseModel` to `src/booking_agent/domain/customers/models.py` with `new()` classmethod and `to_orm()` method
- [x] 3.2 Add `CustomerAIInsights` Pydantic `BaseModel` to `src/booking_agent/domain/customers/models.py` with `new()` classmethod and `to_orm()` method
- [x] 3.3 Remove `notes` field from `Customer` model and `Customer.new()` classmethod

## 4. Backend: Staff Notes DAO + Service

- [x] 4.1 Add `CustomerNoteDAO` with methods: `create`, `get_by_id`, `list_by_customer` (ordered by created_at desc), `update`, `delete`
- [x] 4.2 Add staff note methods to `CustomerService`: `add_note(customer_id, author_id, content)`, `list_notes(customer_id)`, `update_note(note_id, content)`, `delete_note(note_id)` with customer-existence validation

## 5. Backend: AI Insights DAO + Service

- [x] 5.1 Add `CustomerAIInsightsDAO` with methods: `upsert(insights)` (insert or update by customer_id), `get_by_customer(customer_id)`
- [x] 5.2 Create `src/booking_agent/domain/customers/insights.py` with `CustomerInsightsService` class
- [x] 5.3 Implement `generate_insights(customer_id)`: compute statistical insights via SQLAlchemy queries (visit frequency, preferred services, preferred employee, preferred time slots, cancellation rate, booking lead time, no-show count, lifetime value)
- [x] 5.4 Implement chat-derived insights: fetch customer's chat messages (last 50), call Azure OpenAI with structured extraction prompt, parse JSON response into `pain_points` list
- [x] 5.5 Combine statistical + chat insights into single dict, persist via `CustomerAIInsightsDAO.upsert()`
- [x] 5.6 Implement `get_insights(customer_id)` and `refresh_insights(customer_id)` passthrough methods

## 6. Backend: API Models

- [x] 6.1 Add `CustomerNoteCreate(content: str)` and `CustomerNoteUpdate(content: str)` to `src/booking_agent/api/models/customers.py`
- [x] 6.2 Add `CustomerNoteOut(id, customer_id, content, author_name, created_at, updated_at)` with `from_domain()` that resolves author_name from User lookup
- [x] 6.3 Add `CustomerInsightsOut(insights: dict, generated_at: datetime)` to API models
- [x] 6.4 Remove `notes` from `CustomerCreate`, `CustomerUpdate`, and `CustomerOut`

## 7. Backend: API Routes

- [x] 7.1 Add `GET /customers/{customer_id}/notes` — list notes, resolve author_name per note
- [x] 7.2 Add `POST /customers/{customer_id}/notes` — create note, author from authenticated user via `Depends(get_current_user)`
- [x] 7.3 Add `PATCH /customers/{customer_id}/notes/{note_id}` — update note content
- [x] 7.4 Add `DELETE /customers/{customer_id}/notes/{note_id}` — delete note, return 204
- [x] 7.5 Add `GET /customers/{customer_id}/insights` — return cached insights or 404
- [x] 7.6 Add `POST /customers/{customer_id}/insights/refresh` — regenerate and return insights
- [x] 7.7 Update `POST /chat/conversations/{id}/resolve` to trigger `asyncio.create_task(insights_service.refresh_insights(customer_id))` after resolving

## 8. Frontend: Customer Detail Panel

- [x] 8.1 Make customer rows clickable in `CustomersPage.tsx` — open a Sheet on click with selected customer
- [x] 8.2 Build customer header section in the Sheet: name, email, phone, status badge
- [x] 8.3 Build AI Insights section: fetch insights on panel open, display each category as labeled row with icon, `space-y-3` between categories, show "No insights yet" when 404, add Refresh button calling `POST /customers/{id}/insights/refresh`
- [x] 8.4 Build Staff Notes section: fetch notes on panel open, render each note as a bordered card (`rounded-md border p-3`) with content, author name, timestamp, edit/delete buttons; `space-y-3` between cards
- [x] 8.5 Add "+ Add Note" button: opens inline text input + submit button; calls `POST /customers/{id}/notes`
- [x] 8.6 Add inline edit: clicking edit on a note turns content into editable input; save calls `PATCH /customers/{id}/notes/{note_id}`
- [x] 8.7 Add delete confirmation: clicking delete shows confirm dialog; calls `DELETE /customers/{id}/notes/{note_id}`

## 9. Verification

- [x] 9.1 Verify Alembic migration creates both new tables and drops `notes` column
- [x] 9.2 Verify staff note CRUD: create, list, update, delete via API
- [x] 9.3 Verify `author_name` is resolved in note responses
- [x] 9.4 Verify insights generation: `POST /customers/{id}/insights/refresh` returns all 9 insight categories
- [x] 9.5 Verify statistical insights are accurate (match DB data)
- [x] 9.6 Verify chat-derived `pain_points` are extracted from chat history
- [x] 9.7 Verify `GET /customers/{id}/insights` returns 404 when no insights cached
- [x] 9.8 Verify chat resolution triggers async insight regeneration (check generated_at updates)
- [x] 9.9 Verify customer detail panel opens on row click, shows insights and notes with generous spacing
- [x] 9.10 Verify note cards have clear visual separation with borders and spacing
- [x] 9.11 Verify Refresh button regenerates insights and updates display
