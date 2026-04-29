from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class AzureModelConfig(BaseModel):
    provider: Literal["azure_openai"] = "azure_openai"
    model: str
    azure_endpoint: str
    api_key: str
    api_version: str


class DeepSeekModelConfig(BaseModel):
    provider: Literal["deepseek"] = "deepseek"
    model: str
    api_key: str
    base_url: str = "https://api.deepseek.com"


ModelConfig = AzureModelConfig | DeepSeekModelConfig
