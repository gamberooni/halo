from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from booking_agent.domain.chat.models import Platform

logger = logging.getLogger(__name__)

BASE_URL = "https://graph.facebook.com"


class MetaClientError(RuntimeError):
    pass


@dataclass
class WhatsAppTemplateInfo:
    name: str
    status: str
    language: str


def _build_url(graph_api_version: str, path: str) -> str:
    return f"{BASE_URL}/{graph_api_version}/{path.lstrip('/')}"


@dataclass
class MetaClient:
    _client: httpx.AsyncClient
    graph_api_version: str

    async def send_text(
        self,
        platform: Platform,
        recipient_id: str,
        text: str,
        token: str,
        phone_number_id: str | None = None,
    ) -> None:
        headers = {"Authorization": f"Bearer {token}"}

        if platform == Platform.WHATSAPP:
            if phone_number_id is None:
                raise MetaClientError("phone_number_id is required for WhatsApp")
            url = _build_url(self.graph_api_version, f"/{phone_number_id}/messages")
            payload = {
                "messaging_product": "whatsapp",
                "to": recipient_id,
                "type": "text",
                "text": {"body": text},
            }
        else:
            url = _build_url(self.graph_api_version, "/me/messages")
            payload = {
                "recipient": {"id": recipient_id},
                "message": {"text": text},
            }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending text: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_text failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(f"send_text failed: {response.status_code} {response.text[:200]}")

    async def send_typing_on(
        self,
        platform: Platform,
        recipient_id: str,
        token: str,
    ) -> None:
        if platform == Platform.WHATSAPP:
            return

        headers = {"Authorization": f"Bearer {token}"}
        url = _build_url(self.graph_api_version, "/me/messages")
        payload = {
            "recipient": {"id": recipient_id},
            "sender_action": "typing_on",
        }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending typing indicator: {e}") from e

        if response.status_code >= 400:
            raise MetaClientError(
                f"send_typing_on failed: {response.status_code} {response.text[:200]}"
            )

    async def mark_seen(
        self,
        platform: Platform,
        recipient_id: str,
        token: str,
    ) -> None:
        if platform == Platform.WHATSAPP:
            return

        headers = {"Authorization": f"Bearer {token}"}
        url = _build_url(self.graph_api_version, "/me/messages")
        payload = {
            "recipient": {"id": recipient_id},
            "sender_action": "mark_seen",
        }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending mark_seen: {e}") from e

        if response.status_code >= 400:
            raise MetaClientError(f"mark_seen failed: {response.status_code} {response.text[:200]}")

    async def download_media(self, url: str, token: str | None = None) -> bytes:
        headers = {}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"

        try:
            response = await self._client.get(url, headers=headers)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error downloading media: {e}") from e

        if response.status_code >= 400:
            raise MetaClientError(
                f"download_media failed: {response.status_code} {response.text[:200]}"
            )

        return response.content

    async def get_whatsapp_media_url(self, media_id: str, token: str) -> str:
        url = _build_url(self.graph_api_version, f"/{media_id}")
        headers = {"Authorization": f"Bearer {token}"}

        try:
            response = await self._client.get(url, headers=headers)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error resolving media URL: {e}") from e

        if response.status_code >= 400:
            raise MetaClientError(
                f"get_whatsapp_media_url failed: {response.status_code} {response.text[:200]}"
            )

        data = response.json()
        media_url = data.get("url")
        if not media_url:
            raise MetaClientError(f"No URL found in media response: {data}")
        return media_url

    async def send_whatsapp_template(
        self,
        phone_number_id: str,
        to: str,
        template_name: str,
        language_code: str,
        components: list[dict],
        token: str,
    ) -> None:
        url = _build_url(self.graph_api_version, f"/{phone_number_id}/messages")
        headers = {"Authorization": f"Bearer {token}"}
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code},
                "components": components,
            },
        }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending template: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_whatsapp_template failed: template=%s status=%s body=%s",
                template_name,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_whatsapp_template failed: {response.status_code} {response.text[:200]}"
            )

    async def get_whatsapp_template(
        self, waba_id: str, template_name: str, token: str
    ) -> WhatsAppTemplateInfo:
        url = _build_url(
            self.graph_api_version,
            f"/{waba_id}/message_templates",
        )
        headers = {"Authorization": f"Bearer {token}"}
        params = {"name": template_name, "fields": "name,status,language"}

        try:
            response = await self._client.get(url, headers=headers, params=params)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error validating template: {e}") from e

        if response.status_code >= 400:
            raise MetaClientError(
                f"Template validation failed: {response.status_code} {response.text[:200]}"
            )

        data = response.json()
        templates = data.get("data", [])
        if not templates:
            raise MetaClientError(f"Template '{template_name}' not found in WABA {waba_id}")

        t = templates[0]
        return WhatsAppTemplateInfo(
            name=t.get("name", ""),
            status=t.get("status", ""),
            language=t.get("language", ""),
        )
