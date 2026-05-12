# Halo

**Human AI Loop Operations**

Halo is an AI-powered appointment platform for multi-outlet service businesses. It automates the front desk — customers book, reschedule, and cancel via natural language chat — while keeping a human always one tap away when the AI can't resolve something.

---

## The Problem

Running a service business means fielding the same questions hundreds of times a week: *"Is 3pm on Thursday available?", "Can I move my appointment?", "Which therapist does the deep tissue?"* Staff spend a disproportionate amount of their time on scheduling logistics that could be handled automatically — but fully handing that off to a bot risks a poor experience the moment a customer has an unusual request.

The result is a false choice: automate and lose quality, or staff up and cap your margins.

## What Halo Does

Halo resolves this with a three-layer model:

**1 — AI Front Desk**
Customers message on WhatsApp, Messenger, or the web widget. Halo's AI agent handles the full booking workflow: it understands what the customer wants, checks real availability across employees and services, creates or modifies appointments, and confirms — all in natural conversation, without any human involvement.

**2 — Human-in-the-Loop**
When the AI encounters something it can't confidently resolve — a complex request, an upset customer, an edge case — it escalates to your team. Staff get a real-time notification with a structured handover summary: what the customer wants, what the agent tried, and why it got stuck. A staff member claims the conversation, replies directly, and hands control back to the AI when done. The customer experiences a seamless handoff.

**3 — Operations Backend**
Behind the chat is a full multi-outlet management layer: employee schedules and availability rules, service catalogue, business closures, customer records with AI-generated insights, and outbound blast campaigns to customer segments across messaging platforms.

## Who It's For

Halo is built for appointment-driven service businesses that operate across multiple locations and channels — beauty and wellness, physiotherapy, personal training, dental groups, tutoring centres, auto-detailing franchises, and more. The demo instance is "Glow Spa", a fictional two-outlet spa in Kuala Lumpur, but the platform is fully generic: swap the seed data and system prompt, and Halo runs for any service business.

## How "Human AI Loop Operations" Works

The name captures the core architecture:

```
Customer message
      ↓
   AI agent
  handles it?
   ↙      ↘
 Yes        No
  ↓          ↓
Booked    Escalate → Staff reply
              ↓
         Return to AI
```

The loop never breaks. Every conversation either resolves automatically or passes cleanly to a human and back — with full context preserved at every handoff.

---

## Stack

| Layer | Technology |
|---|---|
| AI agent | pydantic-ai + Azure OpenAI / DeepSeek |
| API | FastAPI + SQLAlchemy 2.x async + asyncpg |
| Database | PostgreSQL 17 |
| Messaging | Meta (WhatsApp / Messenger / Instagram) via webhooks |
| Blast dispatch | DBOS |
| Scheduling | APScheduler |
| Frontend | React 19 + Vite + TanStack Query + FullCalendar |
| Package manager | uv |

---

## Quick Start

```bash
# 1. Install dependencies
uv sync --group dev

# 2. Start PostgreSQL
docker compose up -d

# 3. Apply migrations
uv run alembic upgrade head

# 4. Configure environment
cp .env.example .env
# Fill in: HALO__LLM_PROVIDER, HALO__POSTGRES__*, HALO__AUTH__SECRET_KEY

# 5. Seed demo data (Glow Spa)
uv run halo seed

# 6. Create an admin user
uv run halo create-admin-user

# 7. Start the server
uv run halo serve
# Admin SPA → http://localhost:8000
# Customer chat → http://localhost:8000/chat
```

For local development with hot reload:

```bash
make serve-reload
```

---

## CLI

```
uv run halo                     # interactive REPL (AI chat)
uv run halo -m "book me a facial at 3pm friday"
uv run halo serve               # start FastAPI server
uv run halo seed                # seed demo data
uv run halo db-init             # DROP + CREATE + migrate (destructive)
uv run halo create-admin-user   # interactive admin account setup
```

---

## Environment Variables

All variables use the `HALO__` prefix with `__` as the nested delimiter.

```bash
HALO__LLM_PROVIDER=azure_openai     # or "deepseek"
HALO__AZURE_OPENAI__ENDPOINT=
HALO__AZURE_OPENAI__API_KEY=
HALO__AZURE_OPENAI__MODEL=
HALO__POSTGRES__HOST=localhost
HALO__POSTGRES__PORT=5432
HALO__POSTGRES__USER=
HALO__POSTGRES__PASSWORD=
HALO__POSTGRES__DATABASE=
HALO__TIMEZONE=Asia/Kuala_Lumpur
HALO__APP_ENV=dev
HALO__AUTH__SECRET_KEY=
```

---

## Development

```bash
make check          # lint + format + type-check + test
make test-fresh     # spin up test DB, run full suite, tear down
make db-migrate MSG="add column x to table y"
make orval          # regenerate frontend API client (server must be running)
```

See [AGENTS.md](./AGENTS.md) for the full developer reference.
