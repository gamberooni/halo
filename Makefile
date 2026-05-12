.DEFAULT_GOAL := help

# ── Variables ────────────────────────────────────────────────────────────────

HOST              ?= 0.0.0.0
PORT              ?= 8000
COMPOSE_FILE      ?= docker-compose.yml
COMPOSE_TEST_FILE ?= docker-compose.test.yml
MSG               ?= migration
TEST_PG_DSN       ?= postgresql+asyncpg://booking:booking@localhost:5433/booking_test
TEST_ALEMBIC_DSN  ?= postgresql+psycopg2://booking:booking@localhost:5433/booking_test

# ── Help ─────────────────────────────────────────────────────────────────────

.PHONY: help
help:  ## Show available make commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

# ── Dependencies ─────────────────────────────────────────────────────────────

.PHONY: install lock-check
install:  ## Install all dependencies including dev group
	uv sync --directory backend --group dev

lock-check:  ## Verify uv.lock is up to date
	uv lock --directory backend --check

# ── Service ───────────────────────────────────────────────────────────────────

.PHONY: serve serve-reload cli seed db-init
serve:  ## Start FastAPI server
	uv run --directory backend halo serve --host $(HOST) --port $(PORT)

serve-reload:  ## Start FastAPI server with hot reload (development only)
	uv run --directory backend uvicorn halo.api.app:create_app --factory --host $(HOST) --port $(PORT) --reload --log-level info

cli:  ## Start interactive halo REPL
	uv run --directory backend halo

seed:  ## Seed Glow Spa demo data (idempotent — skips existing records)
	uv run --directory backend halo seed

db-init:  ## Reset DB: drop all tables and re-apply all migrations
	uv run --directory backend halo db-init --yes

# ── Docker Compose ────────────────────────────────────────────────────────────

.PHONY: up down restart logs ps build
up:  ## Start all Docker Compose services in the background
	docker compose -f $(COMPOSE_FILE) up -d

down:  ## Stop and remove all Docker Compose services
	docker compose -f $(COMPOSE_FILE) down

restart:  ## Restart all Docker Compose services
	docker compose -f $(COMPOSE_FILE) restart

logs:  ## Tail logs from all services (Ctrl+C to stop)
	docker compose -f $(COMPOSE_FILE) logs -f

ps:  ## Show status of running Docker Compose services
	docker compose -f $(COMPOSE_FILE) ps

build:  ## Build or rebuild Docker images
	docker compose -f $(COMPOSE_FILE) build

# ── Database ──────────────────────────────────────────────────────────────────

.PHONY: db-upgrade db-migrate db-downgrade db-reset
db-upgrade:  ## Apply all pending Alembic migrations
	uv run --directory backend alembic upgrade head

db-migrate:  ## Generate a new Alembic migration (set MSG="description")
	uv run --directory backend alembic revision --autogenerate -m "$(MSG)"

db-downgrade:  ## Roll back the most recent migration
	uv run --directory backend alembic downgrade -1

db-reset:  ## Drop all tables and re-apply all migrations (destructive)
	uv run --directory backend alembic downgrade base
	uv run --directory backend alembic upgrade head

# ── Test Database ─────────────────────────────────────────────────────────────

.PHONY: test-db-up test-db-down test-db-migrate test-db-reset
test-db-up:  ## Start the isolated test Postgres container (port 5433)
	docker compose -f $(COMPOSE_TEST_FILE) up -d
	@echo "Waiting for test DB to be ready..."
	@until docker compose -f $(COMPOSE_TEST_FILE) exec -T postgres-test \
		pg_isready -U booking -d booking_test -q; do sleep 0.5; done
	@echo "Test DB ready."

test-db-down:  ## Stop and remove the test Postgres container
	-docker compose -f $(COMPOSE_TEST_FILE) down -v 2>/dev/null; true

test-db-migrate:  ## Apply all migrations to the test DB
	TEST_ALEMBIC_URL=postgresql+asyncpg://booking:booking@localhost:5433/booking_test \
	uv run --directory backend alembic upgrade head

test-db-reset: test-db-down test-db-up test-db-migrate  ## Full teardown + recreate + migrate test DB

# ── Tests ─────────────────────────────────────────────────────────────────────

.PHONY: test test-unit test-integration test-cov test-fresh
test:  ## Run full test suite against the test DB (must already be up + migrated)
	TEST_PG_DSN=$(TEST_PG_DSN) uv run --directory backend pytest

test-unit:  ## Run unit tests only (no DB required)
	uv run --directory backend pytest tests/unit/

test-integration:  ## Run integration tests only against the test DB
	TEST_PG_DSN=$(TEST_PG_DSN) uv run --directory backend pytest tests/integration/

test-cov:  ## Run tests with coverage report against the test DB
	TEST_PG_DSN=$(TEST_PG_DSN) uv run --directory backend pytest --cov=src/ --cov-report=term-missing

test-fresh: test-db-reset test  ## Spin up a clean test DB, migrate, then run all tests
	$(MAKE) test-db-down

# ── Code Quality ──────────────────────────────────────────────────────────────

.PHONY: lint lint-fix format type-check check
lint:  ## Run ruff linter
	uv run --directory backend ruff check src/ tests/

lint-fix:  ## Run ruff linter and auto-fix safe violations
	uv run --directory backend ruff check --fix src/ tests/

format:  ## Format code with ruff
	uv run --directory backend ruff format src/ tests/

type-check:  ## Run ty type checker (not yet configured)
	@echo "type-check: ty is not installed — skipping (see AGENTS.md)"
	@exit 0

check: lint format test  ## Run all quality checks and tests

# ── Frontend ──────────────────────────────────────────────────────────────────

.PHONY: frontend-install frontend-dev frontend-build frontend-test frontend-test-watch orval generate-openapi
frontend-install:  ## Install frontend dependencies
	cd frontend && npm install

frontend-dev:  ## Start frontend dev server
	cd frontend && npm run dev

frontend-build:  ## Build frontend for production
	cd frontend && npm run build

frontend-test:  ## Run frontend unit tests
	cd frontend && npm test

frontend-test-watch:  ## Run frontend tests in watch mode
	cd frontend && npm run test:watch

generate-openapi:  ## Export OpenAPI spec to frontend/openapi.json (no server required)
	uv run --directory backend python scripts/generate_openapi.py

orval: generate-openapi  ## Generate TypeScript API client from static OpenAPI spec
	cd frontend && npm run orval
