from __future__ import annotations

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from halo.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
)


def _make_test_app() -> FastAPI:
    """Minimal FastAPI app with only the HaloError handler and a few test routes."""
    from fastapi import FastAPI
    from halo.api.app import _halo_error_handler
    from halo.exceptions import HaloError

    app = FastAPI()
    app.add_exception_handler(HaloError, _halo_error_handler)  # type: ignore[arg-type]

    @app.get("/not-found")
    async def trigger_not_found() -> dict:
        raise NotFoundError("Widget 'abc' not found")

    @app.get("/conflict")
    async def trigger_conflict() -> dict:
        raise ConflictError("Time slot is already booked")

    @app.get("/forbidden")
    async def trigger_forbidden() -> dict:
        raise ForbiddenError("You do not have access to this outlet")

    @app.get("/bad-request")
    async def trigger_bad_request() -> dict:
        raise BadRequestError("customer_email is required")

    @app.get("/service-unavailable")
    async def trigger_service_unavailable() -> dict:
        raise ServiceUnavailableError("Meta integration is not configured")

    return app


@pytest.fixture
def test_app() -> FastAPI:
    return _make_test_app()


class TestHaloErrorHandler:
    async def test_not_found_returns_404(self, test_app: FastAPI) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            response = await client.get("/not-found")

        assert response.status_code == 404
        body = response.json()
        assert body["code"] == "NOT_FOUND"
        assert "abc" in body["message"]

    async def test_conflict_returns_409(self, test_app: FastAPI) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            response = await client.get("/conflict")

        assert response.status_code == 409
        body = response.json()
        assert body["code"] == "CONFLICT"
        assert "booked" in body["message"]

    async def test_forbidden_returns_403(self, test_app: FastAPI) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            response = await client.get("/forbidden")

        assert response.status_code == 403
        body = response.json()
        assert body["code"] == "FORBIDDEN"

    async def test_bad_request_returns_400(self, test_app: FastAPI) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            response = await client.get("/bad-request")

        assert response.status_code == 400
        body = response.json()
        assert body["code"] == "BAD_REQUEST"

    async def test_service_unavailable_returns_503(self, test_app: FastAPI) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            response = await client.get("/service-unavailable")

        assert response.status_code == 503
        body = response.json()
        assert body["code"] == "SERVICE_UNAVAILABLE"

    async def test_response_body_has_code_and_message_keys(self, test_app: FastAPI) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            response = await client.get("/not-found")

        body = response.json()
        assert set(body.keys()) == {"code", "message"}
