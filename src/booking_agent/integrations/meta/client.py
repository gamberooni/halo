from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from booking_agent.domain.chat.models import Platform
from booking_agent.settings import settings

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

    async def send_image(
        self,
        platform: Platform,
        recipient_id: str,
        media_url_or_id: str,
        caption: str = "",
        token: str = "",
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
                "type": "image",
                "image": {"link": media_url_or_id, "caption": caption},
            }
        else:
            url = _build_url(self.graph_api_version, "/me/messages")
            payload = {
                "recipient": {"id": recipient_id},
                "message": {
                    "attachment": {
                        "type": "image",
                        "payload": {"url": media_url_or_id, "is_reusable": True},
                    }
                },
            }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending image: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_image failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_image failed: {response.status_code} {response.text[:200]}"
            )

    async def send_video(
        self,
        platform: Platform,
        recipient_id: str,
        media_url_or_id: str,
        caption: str = "",
        token: str = "",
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
                "type": "video",
                "video": {"link": media_url_or_id, "caption": caption},
            }
        else:
            url = _build_url(self.graph_api_version, "/me/messages")
            payload = {
                "recipient": {"id": recipient_id},
                "message": {
                    "attachment": {
                        "type": "video",
                        "payload": {"url": media_url_or_id, "is_reusable": True},
                    }
                },
            }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending video: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_video failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_video failed: {response.status_code} {response.text[:200]}"
            )

    async def send_document(
        self,
        platform: Platform,
        recipient_id: str,
        media_url_or_id: str,
        filename: str = "document",
        token: str = "",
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
                "type": "document",
                "document": {"link": media_url_or_id, "filename": filename},
            }
        else:
            url = _build_url(self.graph_api_version, "/me/messages")
            payload = {
                "recipient": {"id": recipient_id},
                "message": {
                    "attachment": {
                        "type": "file",
                        "payload": {"url": media_url_or_id, "is_reusable": True},
                    }
                },
            }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending document: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_document failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_document failed: {response.status_code} {response.text[:200]}"
            )

    async def send_interactive(
        self,
        platform: Platform,
        recipient_id: str,
        body_text: str,
        buttons: list[dict],
        token: str = "",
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
                "type": "interactive",
                "interactive": {
                    "type": "button",
                    "body": {"text": body_text},
                    "action": {"buttons": buttons},
                },
            }
        else:
            url = _build_url(self.graph_api_version, "/me/messages")
            quick_replies = [
                {
                    "content_type": "text",
                    "title": b.get("title", b.get("label", "")),
                    "payload": b.get("payload", b.get("id", "")),
                }
                for b in buttons
            ]
            payload = {
                "recipient": {"id": recipient_id},
                "message": {
                    "text": body_text,
                    "quick_replies": quick_replies,
                },
            }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending interactive: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_interactive failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_interactive failed: {response.status_code} {response.text[:200]}"
            )

    async def send_carousel(
        self,
        platform: Platform,
        recipient_id: str,
        cards: list[dict],
        token: str = "",
    ) -> None:
        if platform == Platform.WHATSAPP:
            raise MetaClientError("WhatsApp does not support carousel messages")

        headers = {"Authorization": f"Bearer {token}"}
        url = _build_url(self.graph_api_version, "/me/messages")

        elements = []
        for card in cards:
            element = {
                "title": card.get("title", ""),
                "subtitle": card.get("subtitle", ""),
                "image_url": card.get("image_url", ""),
            }
            card_buttons = card.get("buttons", [])
            if card_buttons:
                element["buttons"] = [
                    {
                        "type": b.get("type", "web_url"),
                        "title": b.get("title", b.get("label", "")),
                        "url" if b.get("type") == "web_url" else "payload": (
                            b.get("url", "")
                            if b.get("type") == "web_url"
                            else b.get("payload", b.get("id", ""))
                        ),
                    }
                    for b in card_buttons
                ]
            elements.append(element)

        payload = {
            "recipient": {"id": recipient_id},
            "message": {
                "attachment": {
                    "type": "template",
                    "payload": {
                        "template_type": "generic",
                        "elements": elements,
                    },
                }
            },
        }

        try:
            response = await self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error sending carousel: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_carousel failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_carousel failed: {response.status_code} {response.text[:200]}"
            )

    async def send_template_media(
        self,
        phone_number_id: str,
        to: str,
        template_name: str,
        language_code: str,
        media_id: str,
        body_variables: dict,
        token: str,
    ) -> None:
        url = _build_url(self.graph_api_version, f"/{phone_number_id}/messages")
        headers = {"Authorization": f"Bearer {token}"}

        components = [
            {
                "type": "header",
                "parameters": [
                    {"type": "image", "image": {"id": media_id}},
                ],
            }
        ]

        if body_variables:
            body_params = [
                {"type": "text", "text": body_variables[key]}
                for key in sorted(body_variables.keys())
            ]
            components.append({"type": "body", "parameters": body_params})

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
            raise MetaClientError(f"HTTP error sending template media: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.send_template_media failed: template=%s status=%s body=%s",
                template_name,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"send_template_media failed: {response.status_code} {response.text[:200]}"
            )

    async def upload_media(
        self,
        platform: Platform,
        file_bytes: bytes,
        content_type: str,
        token: str,
        phone_number_id: str | None = None,
    ) -> str:
        if platform == Platform.WHATSAPP:
            if phone_number_id is None:
                raise MetaClientError("phone_number_id is required for WhatsApp")
            url = _build_url(self.graph_api_version, f"/{phone_number_id}/media")
        else:
            url = _build_url(self.graph_api_version, "/me/messages")

        headers = {"Authorization": f"Bearer {token}"}
        files = {"file": ("file", file_bytes, content_type)}

        if platform != Platform.WHATSAPP:
            files["messaging_product"] = (None, "whatsapp")

        try:
            response = await self._client.post(url, headers=headers, files=files)
        except httpx.HTTPError as e:
            raise MetaClientError(f"HTTP error uploading media: {e}") from e

        if response.status_code >= 400:
            logger.error(
                "MetaClient.upload_media failed: platform=%s status=%s body=%s",
                platform,
                response.status_code,
                response.text,
            )
            raise MetaClientError(
                f"upload_media failed: {response.status_code} {response.text[:200]}"
            )

        data = response.json()
        media_id = data.get("id")
        if not media_id:
            raise MetaClientError(f"No media ID in upload response: {data}")
        return media_id

    async def send_blast_message(
        self,
        platform: Platform,
        recipient_id: str,
        message_type: str,
        message_body: str | None = None,
        template_name: str | None = None,
        template_variables: dict | None = None,
        media_url: str | None = None,
        media_id: str | None = None,
        buttons: list[dict] | None = None,
        cards: list[dict] | None = None,
        token: str = "",
        phone_number_id: str | None = None,
    ) -> None:
        if message_type == "text":
            if message_body is None:
                raise MetaClientError("message_body is required for text messages")
            await self.send_text(platform, recipient_id, message_body, token, phone_number_id)

        elif message_type == "template":
            if template_name is None:
                raise MetaClientError("template_name is required for template messages")
            if phone_number_id is None:
                raise MetaClientError("phone_number_id is required for WhatsApp template")
            language_code = settings.meta.template_language_code if settings.meta else "en_US"
            components: list[dict] = []
            if template_variables:
                body_params = [
                    {"type": "text", "text": template_variables[key]}
                    for key in sorted(template_variables.keys())
                ]
                components.append({"type": "body", "parameters": body_params})
            await self.send_whatsapp_template(
                phone_number_id, recipient_id, template_name, language_code, components, token
            )

        elif message_type == "image":
            caption = message_body or ""
            await self.send_image(
                platform, recipient_id, media_url or media_id or "", caption, token, phone_number_id
            )

        elif message_type == "video":
            caption = message_body or ""
            await self.send_video(
                platform, recipient_id, media_url or media_id or "", caption, token, phone_number_id
            )

        elif message_type == "document":
            filename = "document"
            await self.send_document(
                platform,
                recipient_id,
                media_url or media_id or "",
                filename,
                token,
                phone_number_id,
            )

        elif message_type == "template_media":
            if template_name is None:
                raise MetaClientError("template_name is required for template_media")
            if phone_number_id is None:
                raise MetaClientError("phone_number_id is required")
            language_code = settings.meta.template_language_code if settings.meta else "en_US"
            await self.send_template_media(
                phone_number_id,
                recipient_id,
                template_name,
                language_code,
                media_id or "",
                template_variables or {},
                token,
            )

        elif message_type == "interactive":
            body_text = message_body or ""
            await self.send_interactive(
                platform, recipient_id, body_text, buttons or [], token, phone_number_id
            )

        elif message_type == "carousel":
            await self.send_carousel(platform, recipient_id, cards or [], token)

        else:
            raise MetaClientError(f"Unknown message_type: {message_type}")
