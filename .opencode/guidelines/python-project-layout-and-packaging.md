# Lesson: Python Project Layout and Packaging

**Last Updated:** 2026-03-22
**Context:** Any Python project — services, libraries, CLIs, pipelines

---

## Context

Project layout and tooling decisions are made once and are expensive to change later. Getting them right upfront means imports always resolve correctly, dependencies are reproducible across every machine and deployment, and the project is immediately usable by new contributors without manual setup.

This lesson covers the canonical structure for any Python project using `uv`, the `src/` layout, and `pyproject.toml` as the single source of truth.

---

## Pattern: `src/` Layout

Place all package source code under a `src/` directory rather than at the project root.

```
my-project/
├── src/
│   └── mypackage/
│       ├── __init__.py
│       └── core.py
├── tests/
│   └── test_core.py
├── pyproject.toml
└── uv.lock
```

**Why not flat layout?**

With a flat layout (`mypackage/` at the root), Python can import your package directly from the working directory without it being installed. This means tests can silently pass against uninstalled source code and fail in deployment when the package is installed from a wheel. The `src/` layout prevents this — the package is only importable after it has been installed into the environment, which `uv sync` handles automatically.

```
# Flat layout — dangerous
my-project/
├── mypackage/      ← importable from cwd without install
│   └── __init__.py
├── tests/
└── pyproject.toml

# src/ layout — safe
my-project/
├── src/
│   └── mypackage/  ← only importable after uv sync installs it
│       └── __init__.py
├── tests/
└── pyproject.toml
```

Keep `tests/` outside `src/`. Tests are not part of the installable package and should not be shipped in a distribution.

---

## Pattern: `pyproject.toml` as the Single Source of Truth

All project metadata, dependencies, build configuration, and tool configuration live in `pyproject.toml`. No `setup.py`, no `setup.cfg`, no `requirements.txt`.

### Minimal application `pyproject.toml`

```toml
[project]
name = "mypackage"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.111.0",
    "pydantic>=2.0.0",
    "typer>=0.12.0",
]

[dependency-groups]
dev = [
    "pytest>=8.0.0",
    "ruff>=0.4.0",
    "mypy>=1.10.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/mypackage"]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
python_classes = ["Test*"]
addopts = [
    "-ra",
    "--tb=short",
    "--strict-markers",
    "--strict-config",
    "-q",
]
filterwarnings = ["error"]
log_cli = false
log_cli_level = "WARNING"
log_level = "WARNING"
markers = [
    "unit: isolated tests with no I/O",
    "integration: tests that exercise multiple components together",
    "e2e: full system tests through the external interface",
    "db: tests that require a database connection",
    "slow: tests that take more than a few seconds",
    "external: tests that call real external services or APIs",
]
```

### Minimal library `pyproject.toml`

Libraries follow the same structure but declare a broader version range for dependencies to avoid overconstrained installs for users.

```toml
[project]
name = "mylib"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "pydantic>=2.0.0,<3.0.0",  # wider range; users have their own constraints
]
```

### Dependency groups for dev dependencies

Use `[dependency-groups]` (PEP 735) for dev and tooling dependencies. These are not part of the package's published metadata and are never installed by a downstream user. Install groups selectively with `uv sync --group dev`.

```toml
[dependency-groups]
dev = ["pytest>=8.0.0", "ruff>=0.4.0", "mypy>=1.10.0"]
docs = ["mkdocs>=1.5.0"]
```

`[dependency-groups]` differs from `[project.optional-dependencies]` in that optional dependencies are part of the published package metadata and can be installed by users with `pip install mypackage[dev]`. Dependency groups are local-only — they exist purely for development workflow and are never visible to package consumers.

---

## Pattern: `uv` Workflow

`uv` manages the virtual environment, dependency resolution, and lockfile automatically. The `.venv/` directory is created next to `pyproject.toml` and is excluded from version control via an internal `.gitignore` that `uv` writes itself.

### Initial setup

```bash
# Create a new project (generates pyproject.toml, .venv, uv.lock, src/ scaffold)
uv init my-project --lib   # for a library
uv init my-project --app   # for an application

# Sync dependencies into .venv (also runs automatically before uv run)
uv sync

# Include a dependency group
uv sync --group dev
```

### Managing dependencies

```bash
# Add a runtime dependency (updates pyproject.toml and uv.lock)
uv add fastapi

# Add a dependency to a group
uv add --group dev pytest

# Remove a dependency
uv remove fastapi

# Upgrade all dependencies to latest allowed versions
uv lock --upgrade
```

### Running commands

```bash
# Run a command inside the project environment — no manual activation needed
uv run python -m mypackage
uv run pytest
uv run mypy src/

# Run a one-off tool without adding it as a dependency
uvx ruff check src/
```

`uv run` automatically syncs the environment before executing, so the environment is always up to date.

### The lockfile

`uv.lock` records the exact resolved version of every dependency for every platform, OS, and Python version combination. **Always commit `uv.lock` to version control.**

```bash
# uv.lock is committed — never in .gitignore
git add uv.lock

# .venv is never committed — uv excludes it automatically
# (uv writes .venv/.gitignore internally)
```

Committing `uv.lock` guarantees:
- Every developer installs identical package versions.
- CI and deployments reproduce the exact environment that was tested.
- Dependency changes are visible in code review as lockfile diffs.

To explicitly regenerate the lockfile without syncing the environment:

```bash
uv lock          # resolve and write uv.lock
uv lock --check  # verify uv.lock is up to date (useful in CI)
```

---

## Pattern: Entry Points for CLIs

If the project exposes a CLI command, declare it in `pyproject.toml` rather than shipping a standalone script. `uv` installs the entry point into the environment automatically on `uv sync`. Use `typer` to define commands — it provides argument parsing, `--help` generation, and type-safe parameters with minimal boilerplate.

Add `typer` as a runtime dependency:

```toml
[project]
dependencies = [
    "typer>=0.12.0",
]

[project.scripts]
my-tool = "mypackage.cli:app"
```

```python
# src/mypackage/cli.py
import typer

app = typer.Typer()

@app.command()
def run(name: str, verbose: bool = False) -> None:
    """Run the main task."""
    if verbose:
        typer.echo(f"Running with name={name}")
    typer.echo("Done.")

@app.command()
def status() -> None:
    """Show current status."""
    typer.echo("All systems nominal.")
```

```bash
uv run my-tool run Alice --verbose  # invokes the run command
uv run my-tool status               # invokes the status command
uv run my-tool --help               # auto-generated help text
```

Each `@app.command()` function becomes a subcommand. Parameters are derived from type annotations — `str`, `int`, `bool`, `Path`, and `Optional` types are all handled automatically by `typer`.

---

## Steps/Implementation

1. Create the project with `uv init <name> --lib` (library) or `uv init <name> --app` (application/service).
2. Verify the `src/<name>/` directory was created. If not, create it manually and update `[tool.hatch.build.targets.wheel]` to point at `src/<name>`.
3. Define all runtime dependencies in `[project.dependencies]` and dev dependencies in `[dependency-groups]`.
4. Run `uv sync --group dev` to install everything into `.venv/`.
5. Commit `pyproject.toml` and `uv.lock`. Confirm `.venv/` is not tracked (`git status` should not show it).
6. Add `uv lock --check` as a CI step to catch lockfile drift.
7. Use `uv run <command>` for all project commands — do not activate the virtual environment manually in scripts or CI.

---

## Common Mistakes

- **Using flat layout** — importing works from the project root without install, masking packaging bugs that only appear in deployment.
- **Not committing `uv.lock`** — different developers and CI runs resolve different versions, leading to "works on my machine" failures.
- **Manually editing `uv.lock`** — the lockfile is managed by `uv`; manual edits will be overwritten and may corrupt resolution.
- **Using `uv pip install` for project dependencies** — bypasses `pyproject.toml` and leaves the lockfile out of sync. Always use `uv add`.
- **Putting `tests/` inside `src/mypackage/`** — ships test code in the distribution and inflates the installed package size.
- **Mixing `pip` and `uv`** — running `pip install` inside a `uv`-managed environment corrupts the environment state. Use `uv add` or `uvx` exclusively.
- **Pinning overly tight version ranges in a library** — constrains users who have their own dependency trees. Use lower bounds and major-version upper bounds only.
- **Activating `.venv` manually in CI scripts** — use `uv run` instead; it syncs and executes in one step.

---

## Checklist

- [ ] Project uses `src/<name>/` layout; `tests/` is outside `src/`.
- [ ] All metadata, dependencies, and tool config are in `pyproject.toml`; no `setup.py`, `setup.cfg`, or `requirements.txt`.
- [ ] `uv.lock` is committed to version control.
- [ ] `.venv/` is not committed (verify with `git status`).
- [ ] Dev dependencies are declared under `[dependency-groups]`, not under `[project.optional-dependencies]` or in a separate file.
- [ ] CI runs `uv lock --check` to detect lockfile drift.
- [ ] All commands run via `uv run`; no manual virtual environment activation in scripts or CI.
- [ ] CLI entry points are declared in `[project.scripts]`, not as standalone scripts.

---

## Why This Matters

A consistent project layout removes the need for contributors to understand how the project is structured before they can run it. `uv sync` and `uv run` replace a dozen manual steps — creating a virtual environment, activating it, installing dependencies, installing the package in editable mode — with two commands that are always correct. Committing `uv.lock` means the question "which version is running in production?" has an exact, auditable answer in version control.
