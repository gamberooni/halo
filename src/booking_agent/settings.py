from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

from booking_agent.integrations.meta.settings import MetaSettings
from booking_agent.integrations.storage.settings import StorageSettings

if TYPE_CHECKING:
    from booking_agent.agent._models import AzureModelConfig, DeepSeekModelConfig


class ChatSettings(BaseModel):
    idle_timeout_minutes: int = 30
    idle_warning_minutes: int = 2


class GuardrailSettings(BaseModel):
    enabled: bool = True
    pii_scrub_enabled: bool = True
    injection_patterns: list[str] = []


class AzureOpenAISettings(BaseModel):
    endpoint: str = "https://cngeo-mes821q3-eastus2.cognitiveservices.azure.com"
    api_key: str = ""
    api_version: str = "2025-04-01-preview"
    model: str = "gpt-5.2"


class DeepSeekSettings(BaseModel):
    api_key: str = ""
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
    secret_key: str = "change-me-in-production-must-be-32b"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    login_rate_limit: str = "5/minute"
    refresh_rate_limit: str = "30/minute"
    cookie_secure: bool = False
    cors_origins: list[str] = ["http://localhost:3000"]
    staff_see_all_appointments: bool = True


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BOOKING_AGENT__",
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
        from booking_agent.agent._models import AzureModelConfig, DeepSeekModelConfig

        if self.llm_provider == "deepseek":
            return DeepSeekModelConfig(
                model=self.deepseek.model,
                api_key=self.deepseek.api_key,
                base_url=self.deepseek.base_url,
            )
        return AzureModelConfig(
            model=self.azure_openai.model,
            azure_endpoint=self.azure_openai.endpoint,
            api_key=self.azure_openai.api_key,
            api_version=self.azure_openai.api_version,
        )


settings = Settings()
