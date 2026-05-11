from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from halo.integrations.meta.settings import MetaSettings
from halo.integrations.storage.settings import StorageSettings

if TYPE_CHECKING:
    from halo.agent._models import AzureModelConfig, DeepSeekModelConfig


class ChatSettings(BaseModel):
    idle_timeout_minutes: int = 30
    idle_warning_minutes: int = 2


class GuardrailSettings(BaseModel):
    enabled: bool = True
    pii_scrub_enabled: bool = True
    injection_patterns: list[str] = []


class AzureOpenAISettings(BaseModel):
    endpoint: str = ""
    api_key: SecretStr = SecretStr("")
    api_version: str = "2025-04-01-preview"
    model: str = "gpt-5.2"


class DeepSeekSettings(BaseModel):
    api_key: SecretStr = SecretStr("")
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"


class PostgresSettings(BaseModel):
    host: str = "localhost"
    port: int = 5432
    user: str = "booking"
    password: str = "booking"
    database: str = "booking"

    @property
    def dsn(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    @property
    def sync_dsn(self) -> str:
        """Synchronous DSN used by Alembic migrations."""
        return f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


class AuthSettings(BaseModel):
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    login_rate_limit: str = "5/minute"
    refresh_rate_limit: str = "30/minute"
    cookie_secure: bool = True
    cors_origins: list[str] = ["http://localhost:3000"]
    staff_see_all_appointments: bool = True


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HALO__",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    timezone: str = "Asia/Kuala_Lumpur"
    shop_name: str = "Glow Spa"
    app_env: str = "prod"  # "dev" | "prod"
    ws_max_message_bytes: int = 4096
    ws_max_calls_per_minute: int = 20
    llm_provider: str = "azure_openai"
    postgres: PostgresSettings = PostgresSettings()
    azure_openai: AzureOpenAISettings = AzureOpenAISettings()
    deepseek: DeepSeekSettings = DeepSeekSettings()
    auth: AuthSettings = AuthSettings()
    chat: ChatSettings = ChatSettings()
    guardrails: GuardrailSettings = GuardrailSettings()
    meta: MetaSettings | None = None
    storage: StorageSettings | None = None

    @property
    def chat_model_config(self) -> AzureModelConfig | DeepSeekModelConfig:
        from halo.agent._models import AzureModelConfig, DeepSeekModelConfig

        if self.llm_provider == "deepseek":
            return DeepSeekModelConfig(
                model=self.deepseek.model,
                api_key=self.deepseek.api_key.get_secret_value(),
                base_url=self.deepseek.base_url,
            )
        return AzureModelConfig(
            model=self.azure_openai.model,
            azure_endpoint=self.azure_openai.endpoint,
            api_key=self.azure_openai.api_key.get_secret_value(),
            api_version=self.azure_openai.api_version,
        )

    @model_validator(mode="after")
    def _apply_dev_overrides(self) -> Settings:
        if self.app_env == "dev":
            self.auth.cookie_secure = False
        if self.app_env == "prod":
            if not self.auth.secret_key:
                raise ValueError(
                    "Auth secret_key is not set. "
                    "Set HALO__AUTH__SECRET_KEY in your environment or .env file."
                )
            if self.auth.secret_key == "dev-secret-key-do-not-use-in-production":
                raise ValueError(
                    "Auth secret_key is the development placeholder. "
                    "Set HALO__AUTH__SECRET_KEY with a real secret key."
                )
        return self


settings = Settings()
