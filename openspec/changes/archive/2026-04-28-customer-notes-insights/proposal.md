## Why

Staff have no quick way to see a customer's history, preferences, or important notes at a glance. When a customer calls or escalates, staff must manually search through past appointments and chat history to understand who they are. An AI-powered insights panel that automatically summarizes visit patterns, preferred services, booking habits, and pain points — combined with editable staff notes — would give staff immediate context for every customer interaction.

## What Changes

- Replace the unused single `notes` text column on `customers` with a new `customer_notes` table for individual staff notes (with author and timestamp)
- Add a `customer_ai_insights` table to cache AI-generated insights per customer
- Add a `CustomerInsightsService` that generates insights using a hybrid approach: DB queries for statistical insights + Azure OpenAI LLM for chat-derived insights (pain points, concerns)
- Auto-regenerate insights when a chat session is resolved
- Add staff note CRUD endpoints and insight retrieval/refresh endpoints to the API
- Add a customer detail side panel to the Customers page showing AI insights (read-only, with refresh button) and staff notes (editable, individually carded with generous spacing between notes)
- Each note is rendered as a distinct bordered card with clear visual separation for easy readability

### AI Insight Categories
All of the following SHALL be generated:
1. Visit frequency — how often and how many appointments
2. Preferred services — most booked services with counts
3. Preferred employee — most booked employee with ratio
4. Preferred time slots — typical booking time patterns
5. Cancellation rate — percentage of cancelled appointments
6. Pain points / concerns — extracted from chat history via LLM
7. Booking lead time — how far in advance they typically book
8. No-show history — count of no-showed appointments
9. Lifetime value — estimated total spend based on service prices

## Capabilities

### New Capabilities
- `customer-staff-notes`: Individual staff notes on customers with author tracking, stored in a `customer_notes` table, with full CRUD via API and a card-based UI with generous spacing between notes
- `customer-ai-insights`: AI-generated customer insights using hybrid DB stats + LLM chat analysis, cached in a `customer_ai_insights` table, auto-refreshed on chat resolution, with manual refresh button in UI

### Modified Capabilities
- `admin-dashboard`: Customers view gains a clickable row that opens a side panel with AI insights section (read-only) and staff notes section (editable)
- `customer-management`: Remove single `notes` text field. Add staff notes CRUD and insights retrieval/refresh to the service layer and API.

## Impact

- **Database**: New `customer_notes` table (id, customer_id, author_id, content, created_at, updated_at). New `customer_ai_insights` table (id, customer_id, insights JSON, generated_at, created_at, updated_at). Drop `notes` column from `customers` table.
- **Backend domain**: New `CustomerInsightsService`. Updated `CustomerService` with notes CRUD. New `CustomerNote` domain model.
- **Backend API**: 6 new endpoints under `/customers/{id}/notes` and `/customers/{id}/insights`. Remove `notes` from create/update/out models.
- **Backend routes**: `chat.py` resolve endpoint triggers async insight regeneration.
- **Frontend**: `CustomersPage.tsx` — clickable rows opening a Sheet with customer detail panel (AI insights + staff notes).
- **Frontend dependency**: `fuse.js` (shared with other changes)
- **Alembic migration**: new tables + drop column
