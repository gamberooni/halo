# Lesson: Makefile for Common Operations

**Last Updated:** 2026-03-22
**Context:** Any Python project — services, libraries, CLIs, pipelines

---

## Context

A `Makefile` at the project root provides a single, discoverable interface for every common operation in the repo — starting services, running tests, applying migrations, and checking code quality. Contributors run `make` to see what is available and `make <target>` to execute it, without needing to know the underlying tool invocations.

This lesson covers the patterns for writing a clean, self-documenting `Makefile` using `uv`, FastAPI, Docker Compose, Alembic, and `pytest`.

---

## Pattern: Makefile Fundamentals

A `Makefile` consists of targets, dependencies, and commands. Each command line must be indented with a **tab character** — not spaces. Using spaces causes a cryptic `*** missing separator` error that is hard to diagnose.

```makefile
target: dependency  ## Description shown in help output
	command-to-run   # ← this indent is a TAB, not spaces
```

Key conventions used throughout this lesson:

- `@` prefix suppresses echoing the command before running it — use for clean output
- `?=` defines a variable with a default that callers can override via environment: `make serve PORT=9000`
- `.PHONY` declares targets that do not produce a file artifact — prevents `make` from silently skipping a target if a file with the same name exists

```makefile
# Variable with overridable default
PORT ?= 8000

# Phony target declaration
.PHONY: serve

serve:  ## Start the service
	@uv run uvicorn myapp:app --port $(PORT)
```

---

## Pattern: `.DEFAULT_GOAL` and `help`

Set `.DEFAULT_GOAL := help` so that running bare `make` (with no arguments) prints all available commands. The `help` target scrapes `## description` annotations from every target automatically.

```makefile
.DEFAULT_GOAL := help

.PHONY: help
help:  ## Show available make commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'
```

Running `make` with no arguments produces:

```
  help                 Show available make commands
  install              Install all dependencies
  serve                Start FastAPI server
  test                 Run the full test suite
  ...
```

Every target in the Makefile must have a `## description` comment for this to work. Targets without comments are silently omitted from the help output.

---

## Pattern: `uv`-Based Python Commands

Wrap `uv` operations for environment setup and lockfile management.

```makefile
.PHONY: install lock-check

install:  ## Install all dependencies including dev group
	uv sync --group dev

lock-check:  ## Verify uv.lock is up to date
	uv lock --check
```

All Python commands in subsequent targets use `uv run` — this ensures the correct project environment is always used without manual activation.

---

## Pattern: FastAPI Service Commands

Expose host and port as overridable variables. Define the app module path as a variable so it can be changed in one place.

```makefile
HOST ?= 0.0.0.0
PORT ?= 8000
APP  ?= mypackage.main:app

.PHONY: serve serve-reload

serve:  ## Start FastAPI server
	uv run uvicorn $(APP) --host $(HOST) --port $(PORT)

serve-reload:  ## Start FastAPI server with hot reload (development only)
	uv run uvicorn $(APP) --host $(HOST) --port $(PORT) --reload
```

Override at the command line without editing the Makefile:

```bash
make serve PORT=9000
make serve APP=mypackage.api:app HOST=127.0.0.1
```

---

## Pattern: Docker Compose Commands

Wrap `docker compose` operations. Use a variable for the compose file so it can be pointed at an alternative file for different environments.

```makefile
COMPOSE_FILE ?= docker-compose.yml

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
```

Use a staging compose file without editing the Makefile:

```bash
make up COMPOSE_FILE=docker-compose.staging.yml
```

---

## Pattern: Database Commands

Use Alembic for all migration operations. `db-upgrade` applies pending migrations and serves as both the initial setup command and the ongoing migration command.

```makefile
.PHONY: db-upgrade db-migrate db-downgrade db-reset

db-upgrade:  ## Apply all pending Alembic migrations (also use for initial db setup)
	uv run alembic upgrade head

db-migrate:  ## Generate a new Alembic migration (set MSG="description")
	uv run alembic revision --autogenerate -m "$(MSG)"

db-downgrade:  ## Roll back the most recent migration
	uv run alembic downgrade -1

db-reset:  ## Drop all tables and re-apply all migrations from scratch (destructive)
	uv run alembic downgrade base
	uv run alembic upgrade head
```

Generating a new migration:

```bash
make db-migrate MSG="add user email index"
```

`db-reset` downgrades to `base` (removes all tables) then re-applies all migrations from the beginning. This is intended for local development only.

---

## Pattern: Test Commands

Separate targets for each layer of the test pyramid. A combined `test` target runs everything.

```makefile
.PHONY: test test-unit test-integration test-e2e test-cov

test:  ## Run the full test suite
	uv run pytest

test-unit:  ## Run unit tests only
	uv run pytest tests/unit/

test-integration:  ## Run integration tests only
	uv run pytest tests/integration/

test-e2e:  ## Run end-to-end tests only
	uv run pytest tests/e2e/

test-cov:  ## Run tests with coverage report
	uv run pytest --cov=src/ --cov-report=term-missing
```

---

## Pattern: Code Quality Commands

Mirror the CI quality steps from the code quality tooling lesson as individual make targets, plus a combined `check` target that runs all of them.

```makefile
.PHONY: lint lint-fix format type-check check

lint:  ## Run ruff linter
	uv run ruff check src/ tests/

lint-fix:  ## Run ruff linter and auto-fix safe violations
	uv run ruff check --fix src/ tests/

format:  ## Format code with ruff
	uv run ruff format src/ tests/

type-check:  ## Run ty type checker
	uv run ty check

check: lint format type-check test  ## Run all quality checks and tests
```

`check` is the local equivalent of the full CI pipeline. Run it before pushing.

---

## Steps/Implementation

1. Create a `Makefile` at the project root.
2. Set `.DEFAULT_GOAL := help` as the first non-comment line.
3. Add a `help` target using the `grep`/`awk` pattern.
4. Declare all targets as `.PHONY` alongside each target.
5. Add a `## description` comment to every target.
6. Use `?=` for all values that may differ between environments or contributors.
7. Verify tab indentation — if commands produce `*** missing separator`, the file has space indentation.

Full reference Makefile:

```makefile
.DEFAULT_GOAL := help

# ── Variables ────────────────────────────────────────────────────────────────

HOST         ?= 0.0.0.0
PORT         ?= 8000
APP          ?= mypackage.main:app
COMPOSE_FILE ?= docker-compose.yml
MSG          ?= migration

# ── Help ─────────────────────────────────────────────────────────────────────

.PHONY: help
help:  ## Show available make commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Dependencies ─────────────────────────────────────────────────────────────

.PHONY: install lock-check
install:  ## Install all dependencies including dev group
	uv sync --group dev

lock-check:  ## Verify uv.lock is up to date
	uv lock --check

# ── Service ───────────────────────────────────────────────────────────────────

.PHONY: serve serve-reload
serve:  ## Start FastAPI server
	uv run uvicorn $(APP) --host $(HOST) --port $(PORT)

serve-reload:  ## Start FastAPI server with hot reload (development only)
	uv run uvicorn $(APP) --host $(HOST) --port $(PORT) --reload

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
	uv run alembic upgrade head

db-migrate:  ## Generate a new Alembic migration (set MSG="description")
	uv run alembic revision --autogenerate -m "$(MSG)"

db-downgrade:  ## Roll back the most recent migration
	uv run alembic downgrade -1

db-reset:  ## Drop all tables and re-apply all migrations (destructive)
	uv run alembic downgrade base
	uv run alembic upgrade head

# ── Tests ─────────────────────────────────────────────────────────────────────

.PHONY: test test-unit test-integration test-e2e test-cov
test:  ## Run the full test suite
	uv run pytest

test-unit:  ## Run unit tests only
	uv run pytest tests/unit/

test-integration:  ## Run integration tests only
	uv run pytest tests/integration/

test-e2e:  ## Run end-to-end tests only
	uv run pytest tests/e2e/

test-cov:  ## Run tests with coverage report
	uv run pytest --cov=src/ --cov-report=term-missing

# ── Code Quality ──────────────────────────────────────────────────────────────

.PHONY: lint lint-fix format type-check check
lint:  ## Run ruff linter
	uv run ruff check src/ tests/

lint-fix:  ## Run ruff linter and auto-fix safe violations
	uv run ruff check --fix src/ tests/

format:  ## Format code with ruff
	uv run ruff format src/ tests/

type-check:  ## Run ty type checker
	uv run ty check

check: lint format type-check test  ## Run all quality checks and tests
```

---

## Common Mistakes

- **Using spaces instead of tabs** — `make` requires tab indentation for command lines. Spaces produce `*** missing separator. Stop.` Configure your editor to insert literal tabs in `Makefile` files.
- **Missing `.PHONY` declarations** — if a file named `test`, `build`, or `install` exists in the repo, `make` considers the target up to date and silently skips it. Declare every non-file-producing target as `.PHONY`.
- **Hardcoding environment-specific values** — database URLs, ports, and hostnames vary between contributors and environments. Always use `?=` variables.
- **No `help` target or missing `## descriptions`** — a Makefile without self-documentation forces contributors to read the entire file to discover commands. Every target must have a `## description`.
- **Putting complex logic inline** — multi-step conditionals and loops inside a make target are hard to read and debug. Move complex logic into a shell script and call it from the target.
- **Not prefixing noisy commands with `@`** — by default `make` echoes every command before running it. Use `@` on commands where the echo adds no value to reduce output noise.

---

## Checklist

- [ ] `Makefile` exists at the project root.
- [ ] `.DEFAULT_GOAL := help` is set; bare `make` prints available commands.
- [ ] Every target has a `## description` comment.
- [ ] All targets that produce no file artifact are declared `.PHONY`.
- [ ] Environment-specific values (`HOST`, `PORT`, `APP`, `COMPOSE_FILE`) use `?=`.
- [ ] All command lines are indented with tabs — not spaces.
- [ ] A `check` target runs the full quality pipeline locally before pushing.

---

## Why This Matters

A well-structured `Makefile` is the front door of a project. New contributors can run `make` and immediately see every available operation without reading documentation or asking teammates. Wrapping `uv run`, `docker compose`, and `alembic` behind make targets also insulates contributors from remembering exact command syntax — a single canonical invocation lives in one place and is used consistently across local development and CI.
