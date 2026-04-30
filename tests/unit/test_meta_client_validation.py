from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from booking_agent.integrations.meta.client import MetaClient, MetaClientError


@pytest.fixture
async def meta_client():
    return MetaClient(_client=AsyncMock(), graph_api_version="v21.0")


def _mock_response(status_code: int, json_data: dict) -> MagicMock:
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    mock.text = ""
    return mock


async def test_get_whatsapp_template_approved(meta_client: MetaClient):
    meta_client._client.get = AsyncMock(
        return_value=_mock_response(
            200,
            {
                "data": [
                    {
                        "name": "booking_confirmation",
                        "status": "APPROVED",
                        "language": "en_US",
                    }
                ]
            },
        )
    )

    result = await meta_client.get_whatsapp_template(
        waba_id="123456", template_name="booking_confirmation", token="token123"
    )
    assert result.name == "booking_confirmation"
    assert result.status == "APPROVED"
    assert result.language == "en_US"


async def test_get_whatsapp_template_non_approved(meta_client: MetaClient):
    meta_client._client.get = AsyncMock(
        return_value=_mock_response(
            200,
            {
                "data": [
                    {
                        "name": "my_template",
                        "status": "PENDING",
                        "language": "en_US",
                    }
                ]
            },
        )
    )

    result = await meta_client.get_whatsapp_template(
        waba_id="123456", template_name="my_template", token="token123"
    )
    assert result.status == "PENDING"


async def test_get_whatsapp_template_not_found(meta_client: MetaClient):
    meta_client._client.get = AsyncMock(return_value=_mock_response(200, {"data": []}))

    with pytest.raises(MetaClientError, match="not found"):
        await meta_client.get_whatsapp_template(
            waba_id="123456", template_name="nonexistent", token="token123"
        )


async def test_get_whatsapp_template_http_error(meta_client: MetaClient):
    error_response = MagicMock()
    error_response.status_code = 500
    error_response.text = "Internal Server Error"
    meta_client._client.get = AsyncMock(return_value=error_response)

    with pytest.raises(MetaClientError, match="validation failed"):
        await meta_client.get_whatsapp_template(
            waba_id="123456", template_name="any_template", token="token123"
        )
