## Context

The Customers page currently lists customers in a flat table with no detail view. The `customers` table has a `notes` text column that is never surfaced in the frontend. Staff have no way to see a customer's appointment patterns, preferences, or important notes without manually browsing through past appointments and chat history. The booking system already uses Azure OpenAI for the chat agent, so the LLM infrastructure is available for insight generation.

## Goals / Non-Goals

**Goals:**
- Replace the unused `notes` column with individual staff notes (CRUD)
- Add AI-generated customer insights using a hybrid approach (DB stats + LLM chat analysis)
- Auto-regenerate insights when chat sessions are resolved
- Display both in a customer detail side panel with generous spacing for readability

**Non-Goals:**
- Real-time insight updates (only on demand or on chat resolve)
- Customer-facing insights (admin-only)
- Exporting insights or notes
- Insight versioning or history tracking

## Decisions

### 1. Hybrid insight generation: DB stats + LLM for chat analysis

**Choice**: Compute 7 statistical insights via SQLAlchemy queries. Use Azure OpenAI only for `pain_points` extraction from chat messages.

**Alternatives considered**:
- All-LLM approach (feed everything to GPT) — expensive, non-deterministic, risks hallucinating appointment counts
- All-statistical (no LLM) — cannot extract semantic meaning from chat messages
- Separate microservice — overkill for this scale

**Rationale**: DB queries are free, instant, and 100% accurate for counts/ratios. LLM is only used where semantic understanding is needed (extracting health concerns, frustrations from natural language). This minimizes cost and maximizes accuracy.

### 2. LLM prompt design for pain point extraction

**Choice**: Structured system prompt that instructs the LLM to extract factual observations from chat history only:
```
You are analyzing customer chat messages for a booking business.
Extract only factual observations about this customer's concerns, preferences, or conditions
mentioned across their conversations. Return a JSON array of strings.
Do not fabricate or infer information not explicitly stated.
```

**Rationale**: Guard rails against hallucination. The prompt explicitly says "factual observations only" and "do not fabricate". Returns structured JSON for easy storage.

### 3. Fire-and-forget insight regeneration on chat resolve

**Choice**: In `resolve_conversation()` route, use `asyncio.create_task(insights_service.refresh_insights(customer_id))` after resolving.

**Alternatives considered**:
- Background task queue (e.g. Celery) — infrastructure overhead for a single use case
- Synchronous regeneration — blocks the resolve response (unacceptable)
- No auto-regeneration — staff must always manually refresh

**Rationale**: `asyncio.create_task()` is lightweight and runs within the same event loop. If it fails, the cached insights remain stale until the next manual refresh. Acceptable for an admin tool.

### 4. New database tables

**Choice**: Two new tables:

```sql
customer_notes (
  id VARCHAR PK,
  customer_id VARCHAR FK → customers(id) ON DELETE CASCADE,
  author_id VARCHAR FK → users(id) ON DELETE SET NULL,
  content TEXT NOT NULL,
  created_at TIMESTAMPTZ,
  updated_at TIMESTAMPTZ
)

customer_ai_insights (
  id VARCHAR PK,
  customer_id VARCHAR FK → customers(id) ON DELETE CASCADE UNIQUE,
  insights JSONB NOT NULL,
  generated_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ,
  updated_at TIMESTAMPTZ
)
```

**Rationale**: Separate tables keep concerns clean. `customer_ai_insights` has a UNIQUE constraint on `customer_id` for upsert. `customer_notes` uses CASCADE delete so notes are cleaned up with the customer. `author_id` uses SET NULL so notes persist if a staff member is deleted (note shows "Unknown author").

### 5. Drop `notes` column from `customers`

**Choice**: Alembic migration drops the `notes` column after creating `customer_notes` table.

**Migration plan**: Since the column was never used in the frontend, no data migration is needed. The column is simply dropped.

### 6. Customer detail side panel layout

**Choice**: Sheet component (existing UI pattern) with three vertical sections:
1. **Customer header**: name, email, phone, status badge
2. **AI Insights**: each category as a labeled row with icon, `space-y-3` between categories, read-only with Refresh button
3. **Staff Notes**: each note as a bordered card (`rounded-md border p-3`), `space-y-3` between cards, with edit/delete per card and "+ Add Note" at bottom

**Rationale**: The generous spacing (`space-y-3`) between insight categories and between note cards was explicitly requested by the user for readability. Bordered cards make each note visually distinct and scannable.

### 7. API design for notes and insights

**Choice**: 6 new endpoints nested under `/customers/{customer_id}/`:
- `GET /notes` → list notes (newest first)
- `POST /notes` → create note (author from JWT)
- `PATCH /notes/{note_id}` → update content
- `DELETE /notes/{note_id}` → delete
- `GET /insights` → get cached insights (404 if none)
- `POST /insights/refresh` → regenerate and return

**Rationale**: RESTful nesting under the customer resource. Author is derived from the authenticated user's JWT (not from the request body) for security.

### 8. ORM models in infrastructure/orm.py

**Choice**: Add `CustomerNote` and `CustomerAIInsights` ORM models alongside existing models in `infrastructure/orm.py`.

**Rationale**: Follows existing pattern — all ORM models live in one file.

## Risks / Trade-offs

- **[LLM cost per insight generation]** → Each refresh calls Azure OpenAI once with the customer's chat history. For a customer with 10 conversations (~50 messages), this is ~2000 tokens input. Cost is negligible (~$0.01 per refresh at GPT-4o pricing).
- **[Stale insights]** → Insights are cached and only regenerated on chat resolve or manual refresh. Appointment-only changes (new bookings, cancellations) won't update insights until manual refresh. Mitigated by the Refresh button being prominent.
- **[asyncio.create_task() failure]** → If the background task fails, insights stay stale. No retry mechanism. Acceptable — staff can manually refresh.
- **[Dropping notes column]** → Zero-risk since the column was never used in the frontend. Migration is straightforward.
- **[Large chat histories]** → If a customer has hundreds of messages, LLM token usage grows. Mitigated by truncating to last 50 messages in the prompt (recent messages are most relevant for pain points).

## Open Questions

- Should insight generation be limited to the last N months of data (e.g. 6 months) to keep insights relevant? Default: yes, use last 6 months for statistical insights, all-time for chat pain points.
