# Lesson: Testing Strategy

**Last Updated:** 2026-03-22
**Context:** Any Python project — services, libraries, CLIs, pipelines

---

## Context

A test suite is only sustainable if individual tests are independent, fast at the right layer, and test behaviour rather than implementation. This lesson establishes the structural and naming conventions that keep a test suite maintainable as the codebase grows.

Testing is only easy when the code is designed for it. If a test requires extensive mocking or must reach into internal modules to work, that is a signal the production code has a missing DI boundary or an incomplete public API — not a testing problem. See the [Python Library Design Patterns](python-library-design-patterns.md) lesson for the DI patterns that make code naturally testable.

---

## Pattern: Test Pyramid

Organise tests into three layers. The majority of tests should be at the bottom; the top should be minimal.

```
tests/
├── unit/
│   └── test_order.py
├── integration/
│   └── test_order_service.py
└── e2e/
    └── test_checkout_flow.py
```

- **Unit** — test a single class or function in complete isolation. No filesystem, no network, no database. These run in milliseconds and should make up the bulk of the suite.
- **Integration** — test how components work together against real infrastructure (e.g., a real SQLAlchemy session against a test database). Slower; run fewer of these.
- **End-to-end** — test the full system through its external interface (e.g., HTTP). Slowest; keep these minimal and focused on critical paths only.

If a unit test requires mocking to avoid I/O, that is a signal the code has a missing DI boundary — the dependency should be injected rather than constructed internally.

---

## Pattern: Test Naming and Structure

Name every test function using the convention `test_<what>_<condition>_<expected_outcome>`. This makes failures self-describing without reading the test body.

```python
def test_order_subtotal_with_three_items_returns_correct_sum() -> None: ...
def test_payment_processor_when_logger_raises_still_completes() -> None: ...
def test_email_rule_with_missing_at_sign_raises_validation_error() -> None: ...
```

Structure the body using **arrange / act / assert**, with a blank line separating each phase.

```python
def test_order_subtotal_with_three_items_returns_correct_sum() -> None:
    # arrange
    order = Order(items=[10.0, 20.0, 5.0])

    # act
    result = order.subtotal()

    # assert
    assert result == 35.0
```

### Wrapping tests in classes

Group related tests inside a `Test<Subject>` class. This provides:
- A natural namespace — avoids name collisions across test files
- Shared fixtures scoped to the class via `@pytest.fixture` methods
- Logical grouping that mirrors the structure of the subject under test

```python
import pytest
from mypackage.domain import Order


class TestOrderSubtotal:

    def test_with_multiple_items_returns_sum(self) -> None:
        # arrange
        order = Order(items=[10.0, 20.0, 5.0])

        # act
        result = order.subtotal()

        # assert
        assert result == 35.0

    def test_with_empty_items_returns_zero(self) -> None:
        order = Order(items=[])
        assert order.subtotal() == 0.0

    def test_with_single_item_returns_that_item(self) -> None:
        order = Order(items=[42.0])
        assert order.subtotal() == 42.0


class TestOrderValidation:

    def test_with_negative_price_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="negative"):
            Order(items=[-1.0])
```

Do not use `unittest.TestCase` — use plain `pytest` classes (no inheritance required). `pytest` discovers and runs them automatically.

---

## Pattern: Fixture Design

Prefer small, composable fixtures over large monolithic ones. A fixture that creates an entire object graph in one step is hard to reuse and makes it unclear which part of the setup is relevant to each test.

### Factory fixtures

When tests need the same object type but with different inputs, use a factory fixture. The fixture returns a callable; the test controls what varies.

```python
import pytest
from mypackage.domain import Order


@pytest.fixture
def make_order():
    def _make(items: list[float] | None = None) -> Order:
        return Order(items=items or [10.0, 20.0])
    return _make


class TestOrderSubtotal:

    def test_with_custom_items(self, make_order) -> None:
        order = make_order(items=[5.0, 15.0])
        assert order.subtotal() == 20.0

    def test_with_default_items(self, make_order) -> None:
        order = make_order()
        assert order.subtotal() == 30.0
```

### Class-scoped fixtures

Fixtures defined as methods on a test class are scoped to that class automatically. Use this for setup shared across all tests in a class without polluting the global `conftest.py`.

```python
class TestOrderService:

    @pytest.fixture(autouse=True)
    def setup(self, make_order) -> None:
        self.order = make_order(items=[100.0, 50.0])

    def test_subtotal(self) -> None:
        assert self.order.subtotal() == 150.0

    def test_item_count(self) -> None:
        assert len(self.order.items) == 2
```

### Fixture scope guidance

| Scope | Use for |
|---|---|
| `function` (default) | Any fixture that writes or mutates state |
| `class` | Setup shared across all tests in one class |
| `module` | Expensive read-only setup shared within one file |
| `session` | Very expensive setup shared across the entire run (e.g., engine creation) |

Never use `session` scope for a fixture that writes data — one test's writes will leak into another's reads.

---

## Pattern: pytest Markers

Markers classify tests by type and characteristic, enabling selective test runs without relying on directory paths. There are two categories:

- **Layer markers** — `unit`, `integration`, `e2e` — applied automatically based on file path via a `conftest.py` hook
- **Characteristic markers** — `db`, `slow`, `external` — applied manually on individual tests or classes that share that characteristic regardless of layer

### Registering markers

All custom markers must be registered in `pyproject.toml` to avoid `PytestUnknownMarkWarning`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
python_classes = ["Test*"]
markers = [
    # Layer markers — applied automatically by conftest.py
    "unit: isolated tests with no I/O",
    "integration: tests that exercise multiple components together",
    "e2e: full system tests through the external interface",
    # Characteristic markers — applied manually
    "db: tests that require a database connection",
    "slow: tests that take more than a few seconds",
    "external: tests that call real external services or APIs",
]
```

### Auto-applying layer markers from file path

Rather than decorating every test individually, use a `pytest_collection_modifyitems` hook in `conftest.py` to infer and apply the layer marker from the test's file path. This keeps test files clean and ensures the marker is always consistent with the file's location.

```python
# tests/conftest.py
import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Auto-apply layer markers based on test file path."""
    for item in items:
        path = str(item.fspath)
        if "/unit/" in path:
            item.add_marker(pytest.mark.unit)
        elif "/integration/" in path:
            item.add_marker(pytest.mark.integration)
        elif "/e2e/" in path:
            item.add_marker(pytest.mark.e2e)
```

With this hook in place, every test in `tests/unit/` is automatically marked `unit`, every test in `tests/integration/` is automatically marked `integration`, and so on — no decorator required.

### Applying characteristic markers manually

Apply `db`, `slow`, and `external` markers explicitly on tests or classes that have those characteristics. These markers cut across layers — an integration test may or may not use the database; an e2e test may or may not call an external API.

```python
import pytest
from mypackage import OrderRepository
from mypackage.domain import Order


@pytest.mark.db
class TestOrderRepository:
    """All tests in this class require a database connection."""

    def test_save_and_retrieve_order(self, db_session) -> None:
        repo = OrderRepository(session=db_session)
        order = Order(items=[10.0, 20.0])
        repo.save(order)
        retrieved = repo.get(order.id)
        assert retrieved.id == order.id

    def test_get_nonexistent_order_returns_none(self, db_session) -> None:
        repo = OrderRepository(session=db_session)
        assert repo.get(99999) is None


@pytest.mark.external
class TestPaymentGateway:
    """Tests that call the real payment gateway API."""

    def test_charge_returns_transaction_id(self, payment_client) -> None: ...


class TestReportGenerator:

    @pytest.mark.slow
    def test_generates_large_report_within_timeout(self) -> None: ...

    def test_generates_empty_report(self) -> None:  # not slow — no marker needed
        ...
```

### Running tests by marker

```bash
# Run only unit tests
uv run pytest -m unit

# Run only integration tests that also touch the database
uv run pytest -m "integration and db"

# Run everything except slow and external tests
uv run pytest -m "not slow and not external"

# Run all tests that do not require a database
uv run pytest -m "not db"

# Run e2e tests that do not call external services
uv run pytest -m "e2e and not external"
```

### Combining markers with Makefile targets

Update Makefile `test-*` targets to use `-m` marker flags instead of path-based selection. This means the Makefile targets and the markers stay consistent — running `make test-unit` executes exactly the same set of tests as `pytest -m unit`.

```makefile
test:             ## Run the full test suite
	uv run pytest

test-unit:        ## Run unit tests only
	uv run pytest -m unit

test-integration: ## Run integration tests only
	uv run pytest -m integration

test-e2e:         ## Run end-to-end tests only
	uv run pytest -m e2e

test-fast:        ## Run all tests excluding slow and external
	uv run pytest -m "not slow and not external"

test-cov:         ## Run tests with coverage report
	uv run pytest --cov=src/ --cov-report=term-missing
```

---

## Pattern: DB Session Isolation

Each test that touches the database should run inside a transaction that is rolled back on teardown. This is faster than truncating tables and eliminates all ordering dependencies between tests.

```python
# tests/conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from mypackage.db import Base


@pytest.fixture(scope="session")
def engine():
    """Create the engine once for the entire test run."""
    engine = create_engine("postgresql+psycopg2://user:pass@localhost/testdb")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def db_session(engine):
    """Each test gets a transaction that is rolled back on teardown."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()
```

```python
# tests/integration/test_order_repository.py
from mypackage import OrderRepository
from mypackage.domain import Order


@pytest.mark.db
class TestOrderRepository:

    def test_save_and_retrieve_order(self, db_session) -> None:
        # arrange
        repo = OrderRepository(session=db_session)
        order = Order(items=[10.0, 20.0])

        # act
        repo.save(order)
        retrieved = repo.get(order.id)

        # assert
        assert retrieved.id == order.id
        assert retrieved.items == order.items

    def test_get_nonexistent_order_returns_none(self, db_session) -> None:
        repo = OrderRepository(session=db_session)
        assert repo.get(99999) is None
```

Tests that explicitly verify commit or rollback behaviour require a separate fixture that does not wrap in a transaction — add a `db_session_no_transaction` fixture for those cases.

---

## Pattern: Test Only the Public Surface

Always import from the public package surface. Never import from internal module paths.

```python
# correct — imports from the public surface
from mypackage import PaymentProcessor, OrderRepository

# wrong — coupled to an internal path; breaks on any refactor
from mypackage._core.payment import PaymentProcessor
```

Use dependency injection to swap real dependencies for stubs. The stub satisfies the same interface (Protocol or ABC) without performing real I/O.

```python
from mypackage import PaymentProcessor


class StubLogger:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def log(self, message: str) -> None:
        self.messages.append(message)


class TestPaymentProcessor:

    def test_process_logs_message(self) -> None:
        # arrange
        logger = StubLogger()
        processor = PaymentProcessor(logger=logger)

        # act
        processor.process()

        # assert
        assert "Processing..." in logger.messages

    def test_process_does_not_raise_on_empty_input(self) -> None:
        processor = PaymentProcessor(logger=StubLogger())
        processor.process()  # should not raise
```

If a test must reach into an internal module to function, the public API is incomplete — expose what is needed rather than working around it in the test.

---

## Steps/Implementation

1. Create `tests/unit/`, `tests/integration/`, `tests/e2e/`. Add a `conftest.py` at the `tests/` root for shared fixtures (`engine`, `db_session`, factory fixtures).
2. Add `pytest` and `sqlalchemy` to `[dependency-groups] dev` in `pyproject.toml`.
3. Configure `pytest` in `pyproject.toml` under `[tool.pytest.ini_options]`.

```toml
[dependency-groups]
dev = [
    "pytest>=8.0.0",
    "sqlalchemy>=2.0.0",
]

[tool.pytest.ini_options]
# Discovery
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
python_classes = ["Test*"]

# Output and reporting
addopts = [
    "-ra",              # show summary of all non-passing tests at the end
    "--tb=short",       # short traceback format — enough context without noise
    "--strict-markers", # error on any unregistered marker (no silent misses)
    "--strict-config",  # error on unrecognised config keys
    "-q",               # quiet mode; less output per test, summary at end
]

# Treat warnings as errors to catch deprecations early
filterwarnings = [
    "error",
    "ignore::DeprecationWarning:sqlalchemy",  # suppress known SQLAlchemy deprecations
]

# Log capture — emit log records at WARNING and above during test runs
log_cli = false          # set to true locally when debugging to see logs inline
log_cli_level = "WARNING"
log_level = "WARNING"

# Markers
markers = [
    "unit: isolated tests with no I/O",
    "integration: tests that exercise multiple components together",
    "e2e: full system tests through the external interface",
    "db: tests that require a database connection",
    "slow: tests that take more than a few seconds",
    "external: tests that call real external services or APIs",
]
```

4. Add the `pytest_collection_modifyitems` hook to `tests/conftest.py` to auto-apply layer markers.
5. Write domain object and session fixtures in `conftest.py`.
6. Apply `db`, `slow`, and `external` markers manually on the relevant test classes or functions.
7. Group related tests into `Test<Subject>` classes. Use factory fixtures for domain objects.
8. Run the full suite with `uv run pytest` and individual layers with `uv run pytest -m unit`.

---

## Common Mistakes

- **Using unregistered markers** — applying a marker not declared in `[tool.pytest.ini_options]` produces `PytestUnknownMarkWarning` and silently fails marker-based filtering. Register every marker before using it.
- **Testing private methods or internal module paths** — these break on refactors that change structure without changing behaviour.
- **`session`-scoped fixtures that write data** — one test's writes leak into another's reads silently.
- **Relying on test execution order** — each test must be fully independent; order-dependent tests are a sign of shared mutable state.
- **Real I/O in unit tests** — any filesystem, network, or database access in a unit test belongs in integration.
- **Monolithic fixtures** — a single fixture that builds an entire object graph; hard to reuse and obscures which part of the setup each test actually needs.
- **Asserting on too much in one test** — a test that makes ten assertions is testing ten behaviours; split into focused tests so failures are immediately locatable.
- **Only testing the happy path** — error handling, edge cases, and failure modes must be tested explicitly; they are the paths most likely to be wrong.
- **Using `unittest.TestCase`** — use plain `pytest` classes; `TestCase` brings unnecessary ceremony and is incompatible with some `pytest` fixtures.

---

## Checklist

- [ ] All custom markers are registered in `[tool.pytest.ini_options]` markers list.
- [ ] `pytest_collection_modifyitems` hook in `tests/conftest.py` auto-applies `unit`, `integration`, and `e2e` markers by file path.
- [ ] `db`, `slow`, and `external` markers are applied manually on the relevant test classes or functions.
- [ ] Makefile `test-*` targets use `-m` marker flags, not directory paths.
- [ ] Tests are split into `tests/unit/`, `tests/integration/`, and `tests/e2e/`.
- [ ] Related tests are grouped into `Test<Subject>` classes with no `unittest.TestCase` inheritance.
- [ ] All test functions follow the `test_<what>_<condition>_<expected_outcome>` naming convention.
- [ ] Test bodies use the arrange / act / assert structure.
- [ ] Factory fixtures are used where tests need the same object type with different inputs.
- [ ] DB tests use the transaction rollback fixture; no test leaves data behind.
- [ ] All imports in tests come from the public package surface.
- [ ] No unit test touches the filesystem, network, or database.
- [ ] `pytest` is configured in `pyproject.toml` under `[tool.pytest.ini_options]`.
- [ ] Tests run with `uv run pytest`.

---

## Why This Matters

A test suite that is slow, order-dependent, or tightly coupled to implementation details stops being run. The patterns here — the pyramid structure, transaction rollback isolation, factory fixtures, and public surface testing — keep the suite fast, independent, and resilient to refactoring. When tests are easy to write and trustworthy to run, they become the primary tool for understanding and safely changing the codebase.
