from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, APIRouter, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from halo.agent import create_agent
from halo.api.limiter import limiter
from halo.exceptions import HaloError
from halo.api.routes import appointments, availability
from halo.api.routes import admin_users, app_config, auth, chat
from halo.api.routes import customers, employees, services, smart_booking
from halo.api.routes import notifications
from halo.api.routes import outlets, leave
from halo.api.ws import chat as ws_chat
from halo.settings import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from halo.api.deps import _get_db_instance

    db = _get_db_instance()

    logger.info("LLM provider: %s", settings.llm_provider)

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
        from halo.integrations.meta.client import MetaClient

        app.state.meta_client = MetaClient(
            _client=async_client,
            graph_api_version=settings.meta.graph_api_version,
        )

        from halo.integrations.meta.scheduler import start_scheduler

        app.state.meta_scheduler = start_scheduler()

    yield

    if settings.meta is not None:
        if hasattr(app.state, "meta_scheduler"):
            app.state.meta_scheduler.shutdown(wait=False)
        if hasattr(app.state, "meta_client"):
            await app.state.meta_client._client.aclose()

    await db.close()


def _halo_error_handler(request: Request, exc: HaloError) -> JSONResponse:
    from halo.api.models.errors import ErrorDetail

    return JSONResponse(
        status_code=exc.http_status,
        content=ErrorDetail(code=exc.code, message=exc.message).model_dump(),
    )


def _init_dbos(app: FastAPI) -> None:
    from halo.domain.blasts import _dispatch  # noqa: F401
    from dbos import DBOS, DBOSConfig

    dbos_config = DBOSConfig()
    dbos_config["name"] = "halo"
    dbos_config["application_database_url"] = settings.postgres.dsn
    DBOS(config=dbos_config, fastapi=app)
    logging.getLogger("dbos").info("DBOS initialized with DB at %s", settings.postgres.host)


def _resolve_frontend_dist() -> Path:
    """Find the frontend dist directory.

    Walks up from this file's location looking for ``frontend/dist/``.
    This handles two distinct layouts:

    * **Development** — ``backend/src/halo/api/app.py``, project root is 5 levels up.
    * **Docker** — ``/app/src/halo/api/app.py``, project root is 4 levels up.
    """
    current = Path(__file__).resolve().parent
    for _ in range(8):
        candidate = current / "frontend" / "dist"
        if candidate.is_dir():
            return candidate
        current = current.parent
    return Path(__file__).resolve().parent.parent.parent.parent / "frontend" / "dist"


def create_app() -> FastAPI:
    logging.getLogger("halo").setLevel(logging.INFO)

    app = FastAPI(
        title="Halo",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_exception_handler(HaloError, _halo_error_handler)  # type: ignore[arg-type]
    app.add_middleware(SlowAPIMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.auth.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_router = APIRouter(prefix="/api")
    api_router.include_router(appointments.router)
    api_router.include_router(availability.router)
    api_router.include_router(app_config.router)
    api_router.include_router(employees.router)
    api_router.include_router(customers.router)
    api_router.include_router(services.router)
    api_router.include_router(smart_booking.router)
    api_router.include_router(auth.router)
    api_router.include_router(chat.router)
    api_router.include_router(notifications.router)
    api_router.include_router(admin_users.router)
    api_router.include_router(outlets.router)
    api_router.include_router(leave.router)
    api_router.include_router(ws_chat.router)
    from halo.api.routes import templates

    api_router.include_router(templates.router)

    from halo.api.routes import blasts

    api_router.include_router(blasts.router)

    app.include_router(api_router)

    if settings.meta is not None:
        from halo.integrations.meta.webhook import create_meta_router

        app.include_router(create_meta_router())

    _init_dbos(app)

    frontend_dist = _resolve_frontend_dist()

    @app.get("/{full_path:path}", include_in_schema=False)
    async def static_or_spa(full_path: str) -> Response:
        if full_path.startswith("api/") or full_path.startswith("webhook/"):
            return Response(status_code=404)
        candidate = frontend_dist / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        if full_path in ("chat", "chat.html"):
            if settings.app_env != "dev":
                return Response(status_code=404)
            chat_html = frontend_dist / "chat.html"
            if chat_html.is_file():
                return FileResponse(chat_html)
        index = frontend_dist / "index.html"
        if index.is_file():
            return FileResponse(index)
        return Response(status_code=404)

    return app
