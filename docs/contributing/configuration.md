# Configuration System

All environment variables, their types, defaults, and descriptions.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## How configuration works

Halo uses [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) with a `BaseSettings` class. All configuration is loaded from environment variables and/or a `.env` file. There is no YAML or TOML config file — environment variables are the single source of configuration truth.

**Key rules:**
- All variable names use the prefix `HALO__`
- Nested settings use `__` as the delimiter (e.g., `HALO__POSTGRES__HOST`)
- The `.env` file is loaded relative to the current working directory — always run backend commands with `--directory backend`, or the `.env` file won't be found
- Never read `os.environ` directly in application code — always import `settings` from `halo.settings`

```python
# Correct
from halo.settings import settings
dsn = settings.postgres.dsn

# Wrong — do not do this
import os
dsn = os.environ["DATABASE_URL"]
```

---

## Top-level settings

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__APP_ENV` | str | `"prod"` | No | `"dev"` or `"prod"`. Dev mode disables cookie security and relaxes some validations. |
| `HALO__LLM_PROVIDER` | str | `"azure_openai"` | No | `"azure_openai"` or `"deepseek"` |
| `HALO__TIMEZONE` | str | `"Asia/Kuala_Lumpur"` | No | IANA timezone string. Used in the agent system prompt and for localizing times. |
| `HALO__SHOP_NAME` | str | `"Glow Spa"` | No | Demo fixture name. This is the "Glow Spa" demo identity and is not intended to be changed for real deployments. |
| `HALO__WS_MAX_MESSAGE_BYTES` | int | `4096` | No | Max WebSocket message size in bytes |
| `HALO__WS_MAX_CALLS_PER_MINUTE` | int | `20` | No | Rate limit for WebSocket connections per minute |

---

## Database (`HALO__POSTGRES__*`)

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__POSTGRES__HOST` | str | — | Yes | PostgreSQL host |
| `HALO__POSTGRES__PORT` | int | `5432` | No | PostgreSQL port |
| `HALO__POSTGRES__USER` | str | — | Yes | PostgreSQL username |
| `HALO__POSTGRES__PASSWORD` | str | — | Yes | PostgreSQL password |
| `HALO__POSTGRES__DATABASE` | str | — | Yes | PostgreSQL database name |

The `PostgresSettings` class exposes two computed properties:
- `settings.postgres.dsn` → `postgresql+asyncpg://user:pass@host:port/db` (used by SQLAlchemy)
- `settings.postgres.sync_dsn` → `postgresql+psycopg2://...` (used by `db-init` to connect to `template1`)

---

## LLM providers

### Azure OpenAI (`HALO__AZURE_OPENAI__*`)

Used when `HALO__LLM_PROVIDER=azure_openai`.

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__AZURE_OPENAI__ENDPOINT` | str | — | Yes | Azure OpenAI resource endpoint URL |
| `HALO__AZURE_OPENAI__API_KEY` | SecretStr | — | Yes | Azure OpenAI API key |
| `HALO__AZURE_OPENAI__API_VERSION` | str | `"2025-04-01-preview"` | No | Azure OpenAI API version |
| `HALO__AZURE_OPENAI__MODEL` | str | `"gpt-5.2"` | No | Deployment name |

### DeepSeek (`HALO__DEEPSEEK__*`)

Used when `HALO__LLM_PROVIDER=deepseek`.

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__DEEPSEEK__API_KEY` | SecretStr | — | Yes | DeepSeek API key |
| `HALO__DEEPSEEK__BASE_URL` | str | — | Yes | DeepSeek API base URL (e.g., `https://api.deepseek.com/v1`) |
| `HALO__DEEPSEEK__MODEL` | str | `"deepseek-chat"` | No | Model name |

---

## Auth (`HALO__AUTH__*`)

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__AUTH__SECRET_KEY` | str | — | Yes (prod) | HS256 JWT signing secret. Must be non-empty and not `change-me-in-production` in `HALO__APP_ENV=prod`. |
| `HALO__AUTH__ALGORITHM` | str | `"HS256"` | No | JWT algorithm |
| `HALO__AUTH__ACCESS_TOKEN_EXPIRE_MINUTES` | int | `60` | No | Access token lifetime in minutes |
| `HALO__AUTH__REFRESH_TOKEN_EXPIRE_DAYS` | int | `7` | No | Refresh token lifetime in days |
| `HALO__AUTH__LOGIN_RATE_LIMIT` | str | `"5/minute"` | No | slowapi rate limit string for the login endpoint |
| `HALO__AUTH__REFRESH_RATE_LIMIT` | str | `"30/minute"` | No | slowapi rate limit string for the token refresh endpoint |
| `HALO__AUTH__COOKIE_SECURE` | bool | `True` | No | Set to `False` in `HALO__APP_ENV=dev` automatically |
| `HALO__AUTH__CORS_ORIGINS` | list[str] | `[]` | No | Allowed CORS origins |
| `HALO__AUTH__STAFF_SEE_ALL_APPOINTMENTS` | bool | `True` | No | Internal toggle — currently always `True`. Reserved for future access control tightening. |

---

## Chat (`HALO__CHAT__*`)

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__CHAT__IDLE_TIMEOUT_MINUTES` | int | `30` | No | Minutes of inactivity before a conversation is auto-resolved |
| `HALO__CHAT__IDLE_WARNING_MINUTES` | int | `2` | No | Minutes before timeout to send an idle warning message |

---

## Guardrails (`HALO__GUARDRAILS__*`)

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `HALO__GUARDRAILS__ENABLED` | bool | `True` | No | Enable/disable all guardrails |
| `HALO__GUARDRAILS__PII_SCRUB_ENABLED` | bool | `True` | No | Scrub emails and phone numbers from LLM output |
| `HALO__GUARDRAILS__INJECTION_PATTERNS` | list[str] | built-in | No | Additional regex patterns for prompt injection detection |

---

## Meta / WhatsApp (`HALO__META__*`)

The entire `meta` settings block is optional. When not set, the webhook endpoint and APScheduler reminders are disabled.

| Variable | Type | Required | Description |
|----------|------|----------|-------------|
| `HALO__META__VERIFY_TOKEN` | str | Yes (if meta enabled) | Token used to verify the Meta webhook subscription |
| `HALO__META__APP_SECRET` | str | Yes (if meta enabled) | Meta app secret for HMAC-SHA256 webhook signature validation |
| `HALO__META__WABA_ID` | str | Yes (if meta enabled) | WhatsApp Business Account ID |
| `HALO__META__PAGE_ACCESS_TOKENS` | dict[str,str] | Yes (if meta enabled) | Map of `page_id` → access token |
| `HALO__META__PHONE_NUMBER_IDS` | dict[str,str] | No | Map of `page_id` → WhatsApp phone number ID |
| `HALO__META__GRAPH_API_VERSION` | str | No (default `"v21.0"`) | Meta Graph API version |
| `HALO__META__BLAST_MESSAGES_PER_SECOND` | float | No (default `20.0`) | Blast send rate limiting |

---

## Storage (`HALO__STORAGE__*`)

The entire `storage` block is optional. Required only if media upload features are used.

| Variable | Type | Description |
|----------|------|-------------|
| `HALO__STORAGE__ENDPOINT_URL` | str | S3-compatible endpoint URL |
| `HALO__STORAGE__ACCESS_KEY_ID` | str | Access key |
| `HALO__STORAGE__SECRET_ACCESS_KEY` | SecretStr | Secret key |
| `HALO__STORAGE__BUCKET_NAME` | str | Target S3 bucket |
| `HALO__STORAGE__REGION` | str | Region name |

---

## Dev vs prod behavior

When `HALO__APP_ENV=dev`, the settings model automatically applies these overrides:
- `auth.cookie_secure = False` — allows auth cookies over HTTP

When `HALO__APP_ENV=prod`, the settings model validates:
- `auth.secret_key` must be non-empty
- `auth.secret_key` must not be the placeholder value `change-me-in-production`

If either prod validation fails, the application will raise a `ValueError` at startup and refuse to start.
