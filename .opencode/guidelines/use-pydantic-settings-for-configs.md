# Lesson: Use pydantic-settings for project configuration

**Last Updated:** 2026-03-16
**Context:** FastAPI Python services and tools

---

## Context

This project needs a consistent way to load configuration from environment variables and a `.env` file, including nested configuration sections (database, Azure OpenAI, Jina Reader, etc.). The solution should be explicit, type-safe, and easy to test.

## Pattern

Use `pydantic-settings.BaseSettings` as the main configuration entry point, with nested `pydantic.BaseModel` sections for each configuration domain, loaded via environment variables and a project-root `.env` file.

Example:

```python
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

from waystack.core.constants import PROJECT_ROOT


class DatabaseSettings(BaseModel):
    host: str = Field(default="localhost")
    port: int = Field(default=5432)
    database: str = Field(default="waystack")
    user: str = Field(default="waystack")
    password: str = Field(default="waystack")


class AzureOpenAISettings(BaseModel):
    """Azure OpenAI configuration loaded from WS_AZURE_OPENAI__* env vars."""

    endpoint: str
    api_key: str
    deployment_name: str
    api_version: str = Field(default="2024-02-01")


class JinaReaderSettings(BaseModel):
    """Jina AI Reader configuration loaded from WS_JINA_READER__* env vars."""

    base_url: str = Field(default="https://r.jina.ai")
    api_key: str | None = None


class Settings(BaseSettings):
    database: DatabaseSettings = DatabaseSettings()
    azure_openai: AzureOpenAISettings | None = None
    jina_reader: JinaReaderSettings = JinaReaderSettings()

    class Config:
        env_prefix = "WS_"
        env_nested_delimiter = "__"
        # Load from project root .env using a stable, CWD-independent path
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
```

## Steps/Implementation

- Define per-domain config models (e.g., `DatabaseSettings`, `AzureOpenAISettings`) as `pydantic.BaseModel` subclasses.
- Define a top-level `Settings` class that subclasses `BaseSettings` and includes these domain models as fields.
- Use `env_prefix` (e.g., `WS_`) and `env_nested_delimiter` (e.g., `__`) to map nested fields to environment variables like `WS_DATABASE__HOST` and `WS_AZURE_OPENAI__ENDPOINT`.
- Set `env_file` to `PROJECT_ROOT / ".env"` to make loading independent of the current working directory.
- Set `extra = "ignore"` so unexpected environment variables do not break config loading.
- Instantiate a single `settings = Settings()` object in a shared module and import it where needed.

## Common Mistakes

- Mixing multiple configuration mechanisms (manual `os.environ` access plus Pydantic) instead of centralizing on `Settings`.
- Relying on the process working directory to locate `.env` rather than using a stable project root path.
- Forgetting to set `env_nested_delimiter`, which prevents nested models from being populated via env vars.
- Using plain dictionaries instead of typed `BaseModel` sections, losing validation and editor support.

## Checklist

- [ ] New Python services use `pydantic-settings.BaseSettings` for configuration.
- [ ] Configuration is organized into typed `BaseModel` sections by domain.
- [ ] `.env` is loaded via a project-root path, not `cwd`.
- [ ] Environment variables follow the `WS_...__...` naming convention.
- [ ] Call sites import `settings` instead of reading `os.environ` directly.

## Why This Matters

Using `pydantic-settings` with nested `BaseModel` sections provides a single, strongly typed source of truth for configuration. It reduces runtime config bugs, makes defaults and required fields explicit, enables better tooling and validation, and decouples configuration loading from the current working directory.
