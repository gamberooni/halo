from __future__ import annotations

from dataclasses import dataclass

from booking_agent.domain.chat.models import Platform


@dataclass
class MetaEvent:
    platform: Platform
    sender_id: str
    page_id: str
    message_type: str
    text: str | None = None
    media_url: str | None = None
    media_id: str | None = None
    sender_name: str | None = None
    raw: dict | None = None


@dataclass
class MetaStatusEvent:
    platform: Platform
    page_id: str
    message_id: str
    status: str
    timestamp: str | None = None
    recipient_id: str | None = None


def parse_webhook_event(body: dict) -> list[MetaEvent]:
    entries = body.get("entry", [])
    events: list[MetaEvent] = []

    for entry in entries:
        events.extend(_parse_entry(entry))

    return events


def parse_status_events(body: dict) -> list[MetaStatusEvent]:
    entries = body.get("entry", [])
    events: list[MetaStatusEvent] = []

    for entry in entries:
        if "changes" in entry:
            events.extend(_parse_whatsapp_statuses(entry))
        if "messaging" in entry:
            events.extend(_parse_messenger_statuses(entry))

    return events


def _parse_whatsapp_statuses(entry: dict) -> list[MetaStatusEvent]:
    events: list[MetaStatusEvent] = []
    page_id = entry.get("id", "unknown")
    changes = entry.get("changes", [])

    for change in changes:
        if change.get("field") != "messages":
            continue
        value = change.get("value", {})
        statuses = value.get("statuses", [])
        for status in statuses:
            events.append(
                MetaStatusEvent(
                    platform=Platform.WHATSAPP,
                    page_id=page_id,
                    message_id=status.get("id", ""),
                    status=status.get("status", ""),
                    timestamp=status.get("timestamp"),
                    recipient_id=status.get("recipient_id"),
                )
            )

    return events


def _parse_messenger_statuses(entry: dict) -> list[MetaStatusEvent]:
    events: list[MetaStatusEvent] = []
    page_id = entry.get("id", "unknown")
    entry_object = entry.get("object", "page")
    platform = Platform.INSTAGRAM if entry_object == "instagram" else Platform.MESSENGER

    for messaging in entry.get("messaging", []):
        delivery = messaging.get("delivery")
        read = messaging.get("read")
        if delivery is not None:
            mids = delivery.get("mids", [])
            for mid in mids:
                events.append(
                    MetaStatusEvent(
                        platform=platform,
                        page_id=page_id,
                        message_id=mid,
                        status="delivered",
                        timestamp=delivery.get("watermark"),
                    )
                )
        if read is not None:
            events.append(
                MetaStatusEvent(
                    platform=platform,
                    page_id=page_id,
                    message_id=read.get("mid", ""),
                    status="read",
                    timestamp=read.get("watermark"),
                )
            )

    return events


def _parse_entry(entry: dict) -> list[MetaEvent]:
    if "changes" in entry:
        return _parse_whatsapp_entry(entry)
    if "messaging" in entry:
        return _parse_messenger_or_instagram_entry(entry)
    return []


def _parse_whatsapp_entry(entry: dict) -> list[MetaEvent]:
    events: list[MetaEvent] = []

    page_id = entry.get("id", "unknown")
    changes = entry.get("changes", [])

    for change in changes:
        if change.get("field") != "messages":
            continue

        value = change.get("value", {})
        contacts = value.get("contacts", [])
        messages = value.get("messages", [])

        for msg in messages:
            message_type = msg.get("type", "unsupported")
            media_id = None
            media_url = None
            text = None

            if message_type == "text":
                text = msg.get("text", {}).get("body", "")
            elif message_type == "image":
                media_id = msg.get("image", {}).get("id")
            elif message_type == "audio":
                media_id = msg.get("audio", {}).get("id")
            elif message_type == "video":
                pass
            else:
                message_type = "unsupported"

            sender_id = msg.get("from", "")
            sender_name = None
            if contacts:
                sender_name = contacts[0].get("profile", {}).get("name")

            events.append(
                MetaEvent(
                    platform=Platform.WHATSAPP,
                    sender_id=sender_id,
                    page_id=page_id,
                    message_type=message_type,
                    text=text,
                    media_url=media_url,
                    media_id=media_id,
                    sender_name=sender_name,
                    raw=msg,
                )
            )

    return events


def _parse_messenger_or_instagram_entry(entry: dict) -> list[MetaEvent]:
    events: list[MetaEvent] = []
    page_id = entry.get("id", "unknown")
    entry_object = entry.get("object", "page")
    platform = Platform.INSTAGRAM if entry_object == "instagram" else Platform.MESSENGER

    for messaging in entry.get("messaging", []):
        sender = messaging.get("sender", {})
        sender_id = sender.get("id", "")

        message = messaging.get("message")
        if message is None:
            continue

        text = message.get("text")
        attachments = message.get("attachments", [])

        if text:
            events.append(
                MetaEvent(
                    platform=platform,
                    sender_id=sender_id,
                    page_id=page_id,
                    message_type="text",
                    text=text,
                    raw=messaging,
                )
            )
            continue

        for attachment in attachments:
            attach_type = attachment.get("type", "unsupported")
            payload = attachment.get("payload", {})
            media_url = payload.get("url")
            media_id = None

            if attach_type in ("image", "audio", "video"):
                pass
            else:
                attach_type = "unsupported"

            events.append(
                MetaEvent(
                    platform=platform,
                    sender_id=sender_id,
                    page_id=page_id,
                    message_type=attach_type,
                    media_url=media_url,
                    media_id=media_id,
                    raw=messaging,
                )
            )

    return events
