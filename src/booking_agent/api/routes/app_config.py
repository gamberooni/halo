from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from booking_agent.settings import settings

router = APIRouter(prefix="/app", tags=["app"])


class AppConfig(BaseModel):
    app_env: str
    is_dev: bool


@router.get("/config")
async def get_app_config() -> AppConfig:
    """Public endpoint — no auth required. Returns app environment info."""
    return AppConfig(
        app_env=settings.app_env,
        is_dev=settings.app_env == "dev",
    )
