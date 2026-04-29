from __future__ import annotations

from openai import AsyncAzureOpenAI, AsyncOpenAI
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from booking_agent.agent._models import (
    AzureModelConfig,
    DeepSeekModelConfig,
    ModelConfig,
)
from booking_agent.agent.prompts import load_prompt
from booking_agent.agent.tools import register_tools
from booking_agent.deps import BookingDeps
from booking_agent.domain.chat.models import HandoverSummary


def _create_azure_model(cfg: AzureModelConfig) -> OpenAIChatModel:
    client = AsyncAzureOpenAI(
        azure_endpoint=cfg.azure_endpoint,
        api_version=cfg.api_version,
        api_key=cfg.api_key,
    )
    return OpenAIChatModel(
        cfg.model,
        provider=OpenAIProvider(openai_client=client),
    )


def _create_deepseek_model(cfg: DeepSeekModelConfig) -> OpenAIChatModel:
    client = AsyncOpenAI(
        api_key=cfg.api_key,
        base_url=cfg.base_url,
    )
    return OpenAIChatModel(
        cfg.model,
        provider=OpenAIProvider(openai_client=client),
    )


def _create_chat_model(config: ModelConfig) -> OpenAIChatModel:
    match config:
        case AzureModelConfig():
            return _create_azure_model(config)
        case DeepSeekModelConfig():
            return _create_deepseek_model(config)


def create_agent(
    config: ModelConfig,
    shop_name: str,
    today_date: str,
    timezone: str,
    dry_run: bool = False,
    include_tool_groups: set[str] | None = None,
    exclude_tool_groups: set[str] | None = None,
) -> Agent[BookingDeps, str]:
    model = _create_chat_model(config)
    instructions = load_prompt("system").format(
        shop_name=shop_name,
        today_date=today_date,
        timezone=timezone,
    )
    if dry_run:
        instructions += "\n\n" + load_prompt("dry_run")

    agent = Agent(
        model,
        deps_type=BookingDeps,
        instructions=instructions,
    )

    register_tools(agent, include=include_tool_groups, exclude=exclude_tool_groups)

    return agent


def create_summarisation_agent(
    config: ModelConfig,
) -> Agent[None, HandoverSummary]:
    model = _create_chat_model(config)
    agent = Agent(
        model,
        instructions=load_prompt("summarisation"),
        output_type=HandoverSummary,
    )
    return agent
