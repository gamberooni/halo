from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from booking_agent.agent import create_agent
from booking_agent.api.limiter import limiter
from booking_agent.api.routes import appointments, availability
from booking_agent.api.routes import admin_users, app_config, auth, chat
from booking_agent.api.routes import customers, employees, services, smart_booking
from booking_agent.api.routes import notifications
from booking_agent.api.routes import outlets, leave
from booking_agent.api.ws import chat as ws_chat
from booking_agent.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from booking_agent.api.deps import _get_db_instance

    db = _get_db_instance()

    tz = ZoneInfo(settings.timezone)
    today_str = datetime.now(tz).strftime("%A, %B %d, %Y")

    agent = create_agent(
        config=settings.chat_model_config,
        shop_name=settings.shop_name,
        today_date=today_str,
        timezone=settings.timezone,
    )
    app.state.agent = agent
    app.state.active_connections = {}
    app.state.sse_queues = []

    if settings.meta is not None:
        async_client = httpx.AsyncClient(timeout=30.0)
        from booking_agent.integrations.meta.client import MetaClient

        app.state.meta_client = MetaClient(
            _client=async_client,
            graph_api_version=settings.meta.graph_api_version,
        )

        from booking_agent.integrations.meta.scheduler import start_scheduler

        app.state.meta_scheduler = start_scheduler()

    yield

    if settings.meta is not None:
        if hasattr(app.state, "meta_scheduler"):
            app.state.meta_scheduler.shutdown(wait=False)
        if hasattr(app.state, "meta_client"):
            await app.state.meta_client._client.aclose()

    await db.close()


def _init_dbos(app: FastAPI) -> None:
    from booking_agent.domain.blasts import _dispatch  # noqa: F401
    from dbos import DBOS, DBOSConfig

    dbos_config = DBOSConfig()
    dbos_config["name"] = "booking-agent"
    dbos_config["application_database_url"] = settings.postgres.dsn
    DBOS(config=dbos_config, fastapi=app)
    logging.getLogger("dbos").info("DBOS initialized with DB at %s", settings.postgres.host)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Booking Agent",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_middleware(SlowAPIMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.auth.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(appointments.router)
    app.include_router(availability.router)
    app.include_router(app_config.router)
    app.include_router(employees.router)
    app.include_router(customers.router)
    app.include_router(services.router)
    app.include_router(smart_booking.router)
    app.include_router(auth.router)
    app.include_router(chat.router)
    app.include_router(notifications.router)
    app.include_router(admin_users.router)
    app.include_router(outlets.router)
    app.include_router(leave.router)
    app.include_router(ws_chat.router)
    from booking_agent.api.routes import templates

    app.include_router(templates.router)

    from booking_agent.api.routes import blasts

    app.include_router(blasts.router)

    if settings.meta is not None:
        from booking_agent.integrations.meta.webhook import create_meta_router

        app.include_router(create_meta_router())

    _init_dbos(app)

    frontend_dist = Path(__file__).resolve().parent.parent.parent.parent / "frontend" / "dist"

    @app.get("/{full_path:path}", include_in_schema=False)
    async def static_or_spa(full_path: str) -> Response:
        candidate = frontend_dist / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        if full_path in ("chat", "chat.html"):
            chat_html = frontend_dist / "chat.html"
            if chat_html.is_file():
                return FileResponse(chat_html)
        index = frontend_dist / "index.html"
        if index.is_file():
            return FileResponse(index)
        return Response(status_code=404)

    return app
