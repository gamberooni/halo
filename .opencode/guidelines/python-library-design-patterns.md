# Lesson: Python Library Design Patterns

**Last Updated:** 2026-03-22
**Context:** Python library and package development

---

## Context

Designing a Python library is fundamentally different from writing application code. An application owns its dependencies and can change them freely. A library must serve unknown callers, remain stable across versions, and stay easy to use without requiring users to understand its internals.

The central tension in library design is captured by the **KISS principle** (Keep It Simple): every pattern, abstraction, and interface you introduce should reduce complexity for your users, not add ceremony. Before reaching for a design pattern, ask whether a simpler structure achieves the same goal.

The patterns and principles below address the most common library design problems. Each one maps to one or more **SOLID** principles, which provide the architectural reasoning for why the pattern works.

---

## Pattern: Facade — Public API via `__init__.py`

A library typically contains many internal modules. The **Facade** pattern provides a single, stable entry point to that complexity via the package's `__init__.py`. Users import from one place; your internal file structure can change freely beneath it.

**SOLID — Interface Segregation Principle (ISP):** Don't expose everything through one flat surface. Group related symbols into focused sub-namespaces so users only import what they need.

### Namespace hygiene with `__all__`

Define `__all__` in every public submodule to declare what is intentionally exported. Re-export those symbols from `__init__.py`. This prevents internal implementation details from being importable by accident.

```python
# mylib/validators/_rules.py
__all__ = ["EmailRule", "LengthRule"]

class EmailRule: ...
class LengthRule: ...

# mylib/__init__.py
from mylib.validators._rules import EmailRule, LengthRule

__all__ = ["EmailRule", "LengthRule"]
```

Prefix internal modules with an underscore (e.g., `_rules.py`) to signal they are not part of the public contract.

### Segregate by concern, not by implementation

Resist putting every symbol in the top-level namespace. Group related functionality into sub-namespaces so callers can import only what is relevant.

```python
# Too broad — forces users to know the entire library surface
from mylib import EmailRule, LengthRule, connect, retry, parse_csv

# Better — segregated by concern
from mylib.validators import EmailRule, LengthRule
from mylib.io import connect, retry
```

This directly satisfies ISP: each sub-namespace is a focused interface. A caller working with validators has no reason to pull in I/O symbols.

---

## Pattern: Strategy — Interchangeable Logic

When your library performs a task that could be done in multiple ways (e.g., different compression algorithms, serialization formats, validation rules), the **Strategy** pattern lets users plug in their preferred implementation without modifying your core logic.

**SOLID — Open/Closed Principle (OCP):** The library is open for extension (users add new strategies) but closed for modification (the core pipeline never changes).

### Use `typing.Protocol` as the strategy interface

Prefer `typing.Protocol` over an ABC when you want structural (duck-type) compatibility. Callers don't need to explicitly inherit from your interface — they just need to match its shape.

```python
from typing import Protocol

class CompressionStrategy(Protocol):
    def compress(self, data: bytes) -> bytes: ...
    def decompress(self, data: bytes) -> bytes: ...

class GzipCompression:
    def compress(self, data: bytes) -> bytes:
        import gzip
        return gzip.compress(data)

    def decompress(self, data: bytes) -> bytes:
        import gzip
        return gzip.decompress(data)

class ZstdCompression:
    def compress(self, data: bytes) -> bytes: ...
    def decompress(self, data: bytes) -> bytes: ...

class DataPipeline:
    def __init__(self, compression: CompressionStrategy) -> None:
        self.compression = compression  # OCP: extend via new strategy, never modify core

    def run(self, data: bytes) -> bytes:
        return self.compression.compress(data)
```

`GzipCompression` and `ZstdCompression` satisfy `CompressionStrategy` without inheriting from it. Users can supply any object that matches the protocol.

### Type hints and `py.typed`

Fully annotate all public API methods — parameters and return types. Drop an empty `py.typed` marker file in the package root to declare PEP 561 compliance, enabling type checkers (mypy, pyright) to use your annotations.

```
mylib/
    __init__.py
    py.typed      ← empty file; signals this package ships inline types
    validators/
        __init__.py
        _rules.py
```

---

## Pattern: Borg — Shared Monostate

When your library needs a global entity (e.g., a configuration object, a registry), the **Borg** pattern is a Pythonic alternative to the Singleton. Rather than enforcing a single instance, all instances share the same state via a class-level dictionary assigned to `self.__dict__`.

```python
class Config:
    _shared_state: dict = {}

    def __init__(self) -> None:
        self.__dict__ = Config._shared_state

a = Config()
a.debug = True

b = Config()
print(b.debug)  # True — b shares a's state
```

### Thread safety

Borg's shared `_shared_state` dictionary is **not thread-safe** by default. If your library may be used in threaded code, guard writes with a `threading.Lock`.

```python
import threading

class Config:
    _shared_state: dict = {}
    _lock = threading.Lock()

    def __init__(self) -> None:
        self.__dict__ = Config._shared_state

    def set(self, key: str, value: object) -> None:
        with Config._lock:
            Config._shared_state[key] = value

    def get(self, key: str, default: object = None) -> object:
        return Config._shared_state.get(key, default)
```

For async contexts, reads and writes to shared state from coroutines require `asyncio.Lock` instead. If your library targets an async-first environment, document clearly whether the configuration object is safe to mutate from concurrent coroutines.

### KISS: prefer a module-level object when subclassing is not needed

Borg adds complexity. If you don't need multiple instances or subclass compatibility, a plain module-level object is simpler and achieves the same result.

```python
# mylib/_config.py
class _Config:
    debug: bool = False
    timeout: int = 30

config = _Config()  # import and mutate directly; no Borg needed
```

```python
from mylib import config
config.debug = True
```

Reach for Borg only when you genuinely need the ability to subclass the shared entity or create multiple handles to the same state.

---

## Pattern: Adapter — Compatibility Wrapper

Libraries often need to work with third-party or legacy code whose interface doesn't match what your library expects internally. The **Adapter** pattern wraps the external interface and translates it into your library's expected shape without polluting your core logic.

**SOLID — Liskov Substitution Principle (LSP):** The adapter must be a true substitute. Any code that accepts your library's `StorageBackend` interface must work identically when handed an `S3Adapter`. If the adapter changes observable behavior (raises different exceptions, returns different shapes), it violates LSP.

```python
# mylib/storage.py
from abc import ABC, abstractmethod

class StorageBackend(ABC):
    @abstractmethod
    def save(self, path: str, destination: str) -> None: ...

    @abstractmethod
    def load(self, path: str) -> bytes: ...


# Third-party client with a different interface
class LegacyS3Client:
    def upload_file(self, path: str, bucket: str) -> None: ...
    def download_file(self, bucket: str) -> bytes: ...


# Adapter: translates LegacyS3Client into StorageBackend
class S3Adapter(StorageBackend):
    def __init__(self, client: LegacyS3Client) -> None:
        self._client = client

    def save(self, path: str, destination: str) -> None:
        self._client.upload_file(path, destination)  # translate only

    def load(self, path: str) -> bytes:
        return self._client.download_file(path)
```

**KISS:** Keep adapters thin. The adapter's only job is to translate the interface — resist adding validation, caching, retry logic, or any other behavior inside the wrapper. That logic belongs in dedicated components that can be tested in isolation.

---

## Pattern: Dependency Inversion and Injection

**Dependency Inversion Principle (DIP)** is the "D" in SOLID. It states:

1. High-level modules (your core logic) should not depend on low-level modules (specific databases, HTTP clients, loggers). Both should depend on **abstractions**.
2. Abstractions should not depend on details. Details should depend on abstractions.

**Dependency Injection (DI)** is the practical mechanism: pass the dependency into the class (usually via `__init__`) rather than letting the class construct it.

Use DIP to define *how* components relate (via ABCs or Protocols). Use DI to let users *plug in* their own implementations.

### Without DIP — hardcoded dependency

```python
# Bad: PaymentProcessor is locked to SentryLogger forever
class PaymentProcessor:
    def __init__(self) -> None:
        self.logger = SentryLogger()  # hardcoded; cannot swap, cannot test

    def process(self) -> None:
        self.logger.log("Processing...")
```

### With DIP and DI — abstraction as the boundary

```python
from abc import ABC, abstractmethod

# The abstraction — part of your library's public API
class LoggerInterface(ABC):
    @abstractmethod
    def log(self, message: str) -> None: ...

# High-level module depends only on the abstraction
class PaymentProcessor:
    def __init__(self, logger: LoggerInterface) -> None:
        self.logger = logger

    def process(self) -> None:
        self.logger.log("Processing...")

# Low-level detail implements the abstraction
class SentryLogger(LoggerInterface):
    def log(self, message: str) -> None:
        print(f"Sending to Sentry: {message}")
```

**SOLID — Single Responsibility Principle (SRP):** Each injected component does exactly one thing. `SentryLogger` only logs. `PaymentProcessor` only orchestrates payment logic. Neither knows about the other's internals.

### Error handling — define exceptions at the abstraction boundary

Define a custom exception hierarchy as part of your public API. Catch low-level third-party exceptions inside adapters or implementations and re-raise as your library's own types. Internal details must never leak raw to callers.

```python
# mylib/exceptions.py — part of the public surface
class MyLibError(Exception): ...
class StorageError(MyLibError): ...
class ValidationError(MyLibError): ...

# In the adapter implementation
class S3Adapter(StorageBackend):
    def save(self, path: str, destination: str) -> None:
        try:
            self._client.upload_file(path, destination)
        except Exception as e:
            raise StorageError(f"Failed to save {path}") from e  # internal details don't leak
```

Users only need to catch `MyLibError` (or a specific subclass). They are never exposed to `boto3.exceptions.S3UploadFailedError` or any other third-party type.

### Testing the public surface

DI makes testing straightforward: inject a stub or fake through the same `__init__` signature your users call. Always import from the public surface (`mylib`) rather than internal module paths, so your tests exercise the same interface your users depend on.

```python
# tests/test_payment.py
from mylib import PaymentProcessor  # import from public surface only

class StubLogger:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def log(self, message: str) -> None:
        self.messages.append(message)

def test_process_logs_message() -> None:
    logger = StubLogger()
    processor = PaymentProcessor(logger=logger)
    processor.process()
    assert "Processing..." in logger.messages
```

`StubLogger` satisfies `LoggerInterface` without inheriting from it (structural compatibility). The test never touches `SentryLogger` or any real I/O.

---

## Steps/Implementation

1. Start with `__init__.py` as your public API surface. Decide upfront what is public and what is internal. Prefix internal modules with `_`.
2. Define `__all__` in every module that contributes public symbols. Re-export from `__init__.py`.
3. Add `py.typed` to the package root and annotate all public method signatures.
4. Define your custom exception hierarchy in `mylib/exceptions.py` and expose it through `__init__.py`.
5. For every variable behaviour (algorithms, backends, logging), define a `Protocol` or `ABC` in your public API. Accept it via `__init__` parameters, never construct it internally.
6. For third-party or legacy integrations, write a dedicated `Adapter` class. Keep it thin — translate the interface only.
7. Use the Borg pattern (or a module-level object) for shared state such as global config. Add a `threading.Lock` guard if the library may be used in threaded code.
8. Write tests that import exclusively from the public surface. Use injected stubs for all external dependencies.

---

## Common Mistakes

- **Exposing internal module paths in public docs or examples.** If users import from `mylib.validators._rules` instead of `mylib.validators`, any internal refactor breaks their code.
- **Missing `__all__`** in submodules, which allows `from mylib import *` to pull in unintended symbols.
- **Letting third-party exceptions propagate** to callers. Users should never have to catch `boto3`, `httpx`, or `sqlalchemy` errors from a library they didn't directly depend on.
- **Hardcoding concrete implementations** inside high-level classes. This makes the library untestable and locks users into your choices.
- **Overly deep Protocol or ABC hierarchies.** A Protocol with three methods is almost always more usable than an ABC with ten. Prefer narrow interfaces (ISP).
- **Skipping the `threading.Lock` in shared-state objects.** Silent data corruption in threaded code is difficult to debug after the fact.
- **Adding logic to adapters.** An adapter that validates input, retries, or transforms data is no longer just an adapter — it has hidden side effects that violate LSP and make the wrapper hard to reason about.
- **Reaching for Borg when a module-level object suffices.** Unnecessary complexity violates KISS.

---

## Checklist

- [ ] `__init__.py` exports only intended public symbols; internal modules are prefixed with `_`.
- [ ] Every public module defines `__all__`.
- [ ] `py.typed` is present in the package root and all public methods are fully annotated.
- [ ] A custom exception base class (e.g., `MyLibError`) is defined and exported. All internal exceptions are caught and re-raised as library exceptions.
- [ ] Every variable behaviour is expressed as a `Protocol` or `ABC` and accepted via dependency injection.
- [ ] Adapters are thin — they translate interfaces only and contain no business logic.
- [ ] Any shared-state object (Borg or module-level) is guarded with `threading.Lock` for threaded use.
- [ ] Tests import only from the public surface (`mylib`, not `mylib._internal`).
- [ ] Tests use injected stubs or fakes, never real I/O or third-party services.

---

## Why This Matters

A well-designed library separates two concerns that are easy to conflate: the *stability* of the public contract and the *freedom* to evolve the internals. The Facade and namespace hygiene patterns protect the public contract. Dependency Inversion and the Strategy and Adapter patterns protect internal freedom. The Borg pattern and thread-safety guidelines protect runtime correctness.

SOLID gives each of these patterns a precise architectural justification, and KISS keeps them honest: no pattern should be applied unless it reduces complexity for the caller. A library that is hard to use correctly — or easy to misuse — will be abandoned regardless of how elegant its internals are.
