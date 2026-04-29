# Lesson: Code Quality Tooling

**Last Updated:** 2026-03-22
**Context:** Any Python project — services, libraries, CLIs, pipelines

---

## Context

Manual code review should not be the mechanism that catches style inconsistencies, untyped functions, or common bugs. Automated tooling handles these cheaply and consistently on every commit, leaving code review for logic, design, and intent.

The toolchain described here has three layers: linting and formatting (`ruff`), type checking (`ty`), and enforcement hooks (`pre-commit` + CI). All three are configured in `pyproject.toml` — no separate config files.

---

## Pattern: Linting and Formatting with `ruff`

`ruff` is a single tool for both linting and formatting. It replaces `flake8`, `isort`, `pyupgrade`, and `black`. Configuration lives under `[tool.ruff]` in `pyproject.toml`.

```toml
[tool.ruff]
target-version = "py311"
line-length = 88

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "F",    # pyflakes (undefined names, unused imports)
    "I",    # isort (import ordering)
    "UP",   # pyupgrade (modernise syntax for target Python version)
    "B",    # flake8-bugbear (common bug patterns)
    "SIM",  # flake8-simplify (unnecessary complexity)
]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
```

Two commands, two distinct responsibilities:

```bash
# Lint — report rule violations
uv run ruff check src/ tests/

# Lint with auto-fix — fix safe violations in place
uv run ruff check --fix src/ tests/

# Format — rewrite files to match style
uv run ruff format src/ tests/

# Format check — verify formatting without modifying files (use in CI)
uv run ruff format --check src/ tests/
```

Never run `ruff format` or `ruff check --fix` in CI — auto-fixing in CI means committed code was wrong and the pipeline hid it. CI always uses `--check` only.

---

## Pattern: Type Checking with `ty`

`ty` is a fast Python type checker from Astral (the team behind `uv` and `ruff`). It is 10–100x faster than mypy. Configuration lives under `[tool.ty]` in `pyproject.toml`.

When run via `uv run`, `ty` automatically discovers the project `.venv` — no Python path configuration needed.

```bash
uv run ty check           # check all Python files in the project
uv run ty check src/      # check a specific path
```

### Configuration

```toml
[tool.ty.rules]
# Set severity per rule: "error" (non-zero exit), "warn", or "ignore"
division-by-zero = "error"
possibly-unresolved-reference = "warn"

[tool.ty.src]
include = ["src", "tests"]

[tool.ty.terminal]
error-on-warning = true  # exit non-zero on warnings as well as errors
```

### Suppressing violations inline

Use `# ty: ignore[rule-name]` to suppress a specific violation on a line. Always include the rule name and a reason — a bare suppression silently hides all errors on that line.

```python
# correct — rule-specific, with a reason
result = legacy_func()  # ty: ignore[possibly-unresolved-reference]  # third-party stub incomplete

# wrong — suppresses everything silently
result = legacy_func()  # ty: ignore
```

`ty` also respects the standard `# type: ignore` comment for migration compatibility, but `# ty: ignore[rule]` is preferred. If the `unused-ignore-comment` rule is enabled, `ty` will flag suppression comments that no longer suppress anything — keeping the codebase clean over time.

### Per-file rule overrides

Relax specific rules in test files without loosening them globally:

```toml
[[tool.ty.overrides]]
include = ["tests/**"]

[tool.ty.overrides.rules]
possibly-unresolved-reference = "warn"  # downgrade from error in tests
```

---

## Pattern: `pre-commit` Hooks

Hooks run automatically on `git commit` and catch violations before they enter version control. Keep hooks fast — the full hook pipeline should complete in under 10 seconds. Slow checks (full test suite, expensive type checks on large codebases) belong in CI only.

Configuration lives in `.pre-commit-config.yaml` at the project root.

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.0
    hooks:
      - id: ruff
        args: [--fix]       # auto-fix safe violations before commit
      - id: ruff-format     # format files before commit

  - repo: https://github.com/astral-sh/ty
    rev: 0.0.0a6
    hooks:
      - id: ty-check        # type check on every commit
```

Install hooks into the local git repository:

```bash
uv run pre-commit install
```

After installation, hooks fire automatically on every `git commit`. To run manually against all files:

```bash
uv run pre-commit run --all-files
```

`pre-commit` manages its own isolated environments per hook — it does not use the project `.venv`. Add `pre-commit` to `[dependency-groups] dev` so `uv run pre-commit` works without a global installation.

```toml
[dependency-groups]
dev = [
    "pytest>=8.0.0",
    "pre-commit>=3.7.0",
]
```

Note: `ruff` and `ty` hooks pull their own binaries via `pre-commit`'s hook mechanism — they do not need to be listed as project dev dependencies separately.

---

## Pattern: CI Enforcement

Pre-commit hooks can be bypassed locally with `git commit --no-verify`. CI is the authoritative quality gate — it must run independently of the hooks and block merges on failure.

Run each check as a separate step so failures are clearly attributed:

```bash
# 1. Verify lockfile is up to date
uv lock --check

# 2. Install dependencies including dev group
uv sync --group dev

# 3. Lint
uv run ruff check src/ tests/

# 4. Format check (never --fix in CI)
uv run ruff format --check src/ tests/

# 5. Type check
uv run ty check

# 6. Tests
uv run pytest
```

All steps should run on every PR. PRs are blocked from merging until all steps pass.

---

## Steps/Implementation

1. Add `pre-commit` to `[dependency-groups] dev` in `pyproject.toml`.
2. Add `[tool.ruff]`, `[tool.ruff.lint]`, `[tool.ruff.format]`, and `[tool.ty]` config blocks to `pyproject.toml`.
3. Create `.pre-commit-config.yaml` at the project root with `ruff` and `ty` hooks.
4. Run `uv run pre-commit install` to register hooks with git.
5. Run `uv run pre-commit run --all-files` to check the current state of the codebase and fix any existing violations.
6. Add all six CI steps to the project's pipeline configuration.

Full `pyproject.toml` quality tooling config:

```toml
[dependency-groups]
dev = [
    "pytest>=8.0.0",
    "pre-commit>=3.7.0",
]

[tool.ruff]
target-version = "py311"
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"

[tool.ty.rules]
division-by-zero = "error"
possibly-unresolved-reference = "warn"

[tool.ty.src]
include = ["src", "tests"]

[tool.ty.terminal]
error-on-warning = true
```

---

## Common Mistakes

- **Disabling rules project-wide** instead of addressing the root cause — a broad `ignore` list in `[tool.ruff.lint]` defeats the purpose of linting.
- **Using `# ty: ignore` without a rule name** — suppresses all errors on the line silently; always use `# ty: ignore[rule-name]  # reason`.
- **Using `# type: ignore` when migrating to `ty`** — works but is less precise and can accumulate stale suppressions; prefer `# ty: ignore[rule]`.
- **Running `ruff format` or `ruff check --fix` in CI** — auto-fixing in CI means the pipeline passes while hiding that committed code was incorrectly formatted or contained fixable violations.
- **Not running pre-commit in CI** — hooks can be bypassed locally with `--no-verify`; CI is the authoritative gate.
- **Skipping `uv lock --check` in CI** — lockfile drift goes undetected; a developer who runs `uv add` without committing `uv.lock` silently breaks other contributors' environments.
- **Adding slow checks to pre-commit** — hooks that take 30+ seconds get bypassed; keep the hook pipeline under 10 seconds.

---

## Checklist

- [ ] `pre-commit` is in `[dependency-groups] dev`.
- [ ] `[tool.ruff]`, `[tool.ruff.lint]`, `[tool.ruff.format]`, and `[tool.ty]` are configured in `pyproject.toml`; no separate config files.
- [ ] `.pre-commit-config.yaml` exists at the project root with `ruff` and `ty` hooks.
- [ ] `uv run pre-commit install` has been run; hooks fire on `git commit`.
- [ ] All `# ty: ignore` comments include a rule name and a reason comment.
- [ ] CI runs all six quality steps independently; PRs are blocked on failure.
- [ ] CI uses `ruff format --check`, not `ruff format`.
- [ ] CI uses `uv lock --check` to detect lockfile drift.

---

## Why This Matters

Code quality tooling is most valuable when it is invisible — running automatically on commit and in CI without requiring developers to remember to run it. `ruff` eliminates entire categories of style debates from code review. `ty` catches type mismatches and missing annotations at development time, not in production. `pre-commit` makes violations impossible to accidentally commit. Together, these tools shift quality enforcement left — to the moment the code is written, not the moment it is deployed.
