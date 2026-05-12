from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from halo.api._escalation import handle_escalation
from halo.agent.guardrails import check_input, scrub_output, REDIRECT_MESSAGE
from halo.api.deps import _get_db_instance
from halo.deps import BookingDeps
from halo.domain.appointments.service import AppointmentService
from halo.domain.availability.service import AvailabilityService
from halo.domain.chat.models import ConversationStatus, MessageRole, Platform
from halo.domain.chat.service import ChatService, messages_to_pydantic_ai
from halo.domain.customers.service import CustomerService
from halo.domain.smart_booking.service import SmartBookingService
from halo.integrations.meta._parser import (
    MetaEvent,
    MetaStatusEvent,
    parse_webhook_event,
    parse_status_events,
)
from halo.integrations.meta._transcription import _describe_image, _transcribe_audio
from halo.integrations.meta.client import MetaClient, MetaClientError
from halo.settings import settings

logger = logging.getLogger(__name__)


def create_meta_router() -> APIRouter:
    router = APIRouter(prefix="/webhook/meta", tags=["meta-webhook"])

    @router.get("")
    async def verify_webhook(
        hub_mode: str = Query(..., alias="hub.mode"),
        hub_verify_token: str = Query(..., alias="hub.verify_token"),
        hub_challenge: str = Query(..., alias="hub.challenge"),
    ) -> Any:
        if settings.meta is None:
            raise HTTPException(status_code=503, detail="Meta integration not configured")

        if hub_mode != "subscribe" or hub_verify_token != settings.meta.verify_token:
            raise HTTPException(status_code=403, detail="Verification failed")

        return int(hub_challenge) if hub_challenge.isdigit() else hub_challenge

    @router.post("")
    async def receive_event(
        request: Request,
        background_tasks: BackgroundTasks,
        x_hub_signature_256: str = Header(default="", alias="X-Hub-Signature-256"),
    ) -> dict:
        if settings.meta is None:
            raise HTTPException(status_code=503, detail="Meta integration not configured")

        raw_body = await request.body()
        signature = x_hub_signature_256.removeprefix("sha256=")

        expected = hmac.new(
            settings.meta.app_secret.encode(),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(signature, expected):
            raise HTTPException(status_code=403, detail="Invalid signature")

        body = json.loads(raw_body)
        events = parse_webhook_event(body)
        status_events = parse_status_events(body)

        for event in events:
            background_tasks.add_task(_process_event, event, dict(request.app.state))

        for status_event in status_events:
            background_tasks.add_task(_process_status_event, status_event, dict(request.app.state))

        return {"status": "ok"}

    return router


_PROCESSING_SEM = asyncio.Semaphore(5)  # limit concurrent webhook event processing


async def _process_event(event: MetaEvent, app_state: dict) -> None:
    async with _PROCESSING_SEM:
        try:
            await _do_process_event(event, app_state)
        except Exception:
            logger.exception("Failed to process Meta event from %s", event.sender_id)


async def _do_process_event(event: MetaEvent, app_state: dict) -> None:
    meta_settings = settings.meta
    if meta_settings is None:
        return

    token = meta_settings.page_access_tokens.get(event.page_id)
    if token is None:
        logger.error("No access token found for page_id %s", event.page_id)
        return

    meta_client: MetaClient = app_state.get("meta_client")
    if meta_client is None:
        logger.error("MetaClient not available on app state")
        return

    phone_number_id = meta_settings.phone_number_ids.get(event.page_id)

    if event.platform != Platform.WHATSAPP:
        try:
            await meta_client.mark_seen(event.platform, event.sender_id, token)
        except MetaClientError:
            logger.debug("mark_seen failed (non-critical)")

        try:
            await meta_client.send_typing_on(event.platform, event.sender_id, token)
        except MetaClientError:
            logger.debug("send_typing_on failed (non-critical)")

    db = _get_db_instance()
    try:
        message_text = await _resolve_message_text(event, meta_client, token)

        session = db.session()  # fresh session after potential long media download
        chat_svc = ChatService(session=session)
        customer_svc = CustomerService(session=session)

        sender_name = event.sender_name or event.sender_id
        email = f"{event.platform.value}:{event.sender_id}@placeholder.local"

        customer = await _get_or_create_meta_customer(customer_svc, sender_name, email, event)
        await session.flush()

        conversation = await chat_svc.get_or_create_conversation(
            customer_id=customer.id,
            platform=event.platform.value,
            platform_conversation_id=event.sender_id,
        )

        await _update_preferred_channel(customer.id, event.platform, session)

        handoff_reply = await _handle_human_shortcircuit(
            conversation, chat_svc, message_text, meta_client, event, token, phone_number_id
        )
        if handoff_reply is not None:
            await session.commit()
            return

        await chat_svc.add_message(
            conversation_id=conversation.id,
            role=MessageRole.CUSTOMER,
            content=message_text,
        )

        handled = await _handle_opt_out_keyword(
            message_text,
            event.platform.value,
            customer.id,
            meta_client,
            event,
            token,
            phone_number_id,
        )
        if handled:
            await session.commit()
            return

        if await _handle_guardrail_block(
            message_text, conversation.id, chat_svc, meta_client, event, token, phone_number_id
        ):
            await session.commit()
            return

        reply_text = await _run_agent(
            message_text, conversation, chat_svc, session, meta_client, event, token, app_state
        )

        await chat_svc.add_message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=scrub_output(reply_text, settings.guardrails),
        )

        try:
            await meta_client.send_text(
                event.platform, event.sender_id, reply_text, token, phone_number_id
            )
        except MetaClientError:
            logger.exception("Failed to send reply to Meta for conversation %s", conversation.id)

        await session.commit()
    finally:
        await session.close()


async def _handle_human_shortcircuit(
    conversation,
    chat_svc: ChatService,
    message_text: str,
    meta_client: MetaClient,
    event: MetaEvent,
    token: str,
    phone_number_id: str | None,
) -> str | None:
    """Short-circuit: if conversation is human-handled, store message and send holding reply.

    Returns the holding reply text if handled, None otherwise.
    """
    if conversation.status == ConversationStatus.RESOLVED:
        conversation = await chat_svc.update_status(conversation.id, ConversationStatus.ACTIVE)

    if conversation.status not in (
        ConversationStatus.PENDING_HUMAN,
        ConversationStatus.HUMAN_ACTIVE,
    ):
        return None

    await chat_svc.add_message(
        conversation_id=conversation.id,
        role=MessageRole.CUSTOMER,
        content=message_text,
    )

    reply = "Your request is being reviewed by our team. We'll get back to you shortly."
    try:
        await meta_client.send_text(event.platform, event.sender_id, reply, token, phone_number_id)
    except MetaClientError:
        logger.debug("Holding reply send failed (non-critical)")
    return reply


async def _handle_guardrail_block(
    message_text: str,
    conversation_id: str,
    chat_svc: ChatService,
    meta_client: MetaClient,
    event: MetaEvent,
    token: str,
    phone_number_id: str | None,
) -> bool:
    """Check guardrails and send redirect if blocked. Returns True if blocked."""
    guard_result = check_input(message_text, settings.guardrails)
    if not guard_result.blocked:
        return False

    reply_text = REDIRECT_MESSAGE
    await chat_svc.add_message(
        conversation_id=conversation_id,
        role=MessageRole.ASSISTANT,
        content=reply_text,
    )
    try:
        await meta_client.send_text(
            event.platform, event.sender_id, reply_text, token, phone_number_id
        )
    except MetaClientError:
        logger.debug("Guardrail redirect send failed (non-critical)")
    return True


async def _run_agent(
    message_text: str,
    conversation,
    chat_svc: ChatService,
    session: AsyncSession,
    meta_client: MetaClient,
    event: MetaEvent,
    token: str,
    app_state: dict,
) -> str:
    history = await chat_svc.get_history(conversation.id)
    agent_history = messages_to_pydantic_ai(history)

    agent = app_state.get("agent")
    if agent is None:
        logger.error("Agent not available on app state")
        return "I'm sorry, the booking assistant is currently unavailable."

    try:
        await meta_client.send_typing_on(event.platform, event.sender_id, token)
    except MetaClientError:
        logger.debug("Failed to send typing indicator to %s", event.sender_id, exc_info=True)

    from zoneinfo import ZoneInfo

    tz = ZoneInfo(settings.timezone)
    booking_svc = AppointmentService(session=session)
    avail_svc = AvailabilityService(session=session)
    smart_svc = SmartBookingService(session=session)
    deps = BookingDeps(
        booking=booking_svc,
        availability=avail_svc,
        smart_booking=smart_svc,
        session=session,
        timezone=tz,
        outlet_id=conversation.outlet_id,
    )

    try:
        result = await agent.run(message_text, deps=deps, message_history=agent_history)
        reply_text = result.output
    except Exception:
        logger.exception("Agent run failed for conversation")
        return "I'm sorry, I encountered an error. Please try again."

    if reply_text.startswith("ESCALATE_TO_HUMAN:"):
        reason = reply_text[len("ESCALATE_TO_HUMAN:") :]
        await handle_escalation(conversation.id, reason, chat_svc, app_state)
        reply_text = "I've connected you with our team. A staff member will be with you shortly."

    return reply_text


async def _resolve_message_text(
    event: MetaEvent,
    meta_client: MetaClient,
    token: str,
) -> str:
    if event.message_type == "text" and event.text:
        return event.text

    if event.message_type == "audio":
        if event.media_url:
            audio_bytes = await meta_client.download_media(event.media_url, token)
        elif event.media_id:
            media_url = await meta_client.get_whatsapp_media_url(event.media_id, token)
            audio_bytes = await meta_client.download_media(media_url)
        else:
            return "[Customer sent a voice note]"

        try:
            transcript = await _transcribe_audio(audio_bytes)
            return f"[Voice note]: {transcript}"
        except Exception:
            logger.exception("Audio transcription failed")
            return "[Voice note]: transcription failed"

    if event.message_type == "image":
        if event.media_url:
            image_bytes = await meta_client.download_media(event.media_url, token)
        elif event.media_id:
            media_url = await meta_client.get_whatsapp_media_url(event.media_id, token)
            image_bytes = await meta_client.download_media(media_url)
        else:
            return "[Customer sent an image]"

        try:
            description = await _describe_image(image_bytes)
            return f"[Image]: {description}"
        except Exception:
            logger.exception("Image description failed")
            return "[Customer sent an image]"

    if event.message_type == "video":
        return "[Customer sent a video attachment]"

    return "[Customer sent an unsupported attachment]"


async def _get_or_create_meta_customer(
    customer_svc: CustomerService,
    name: str,
    email: str,
    event: MetaEvent,
):
    phone = event.sender_id if event.platform == Platform.WHATSAPP else None
    whatsapp_id = None
    messenger_id = None
    instagram_id = None
    if event.platform == Platform.WHATSAPP:
        whatsapp_id = event.sender_id
    elif event.platform == Platform.MESSENGER:
        messenger_id = event.sender_id
    elif event.platform == Platform.INSTAGRAM:
        instagram_id = event.sender_id
    return await customer_svc.get_or_create(
        name=name,
        email=email,
        phone=phone,
        whatsapp_id=whatsapp_id,
        messenger_id=messenger_id,
        instagram_id=instagram_id,
    )


async def _update_preferred_channel(
    customer_id: str,
    platform: Platform,
    session: AsyncSession,
) -> None:
    try:
        svc = CustomerService(session=session)
        await svc.set_preferred_channel_if_unset(customer_id, platform)
    except Exception:
        logger.exception("Failed to update preferred_channel for customer %s", customer_id)


def _check_opt_out_keyword(text: str) -> bool:
    keywords = {"STOP", "UNSUBSCRIBE", "BERHENTI", "OPT OUT"}
    return text.strip().upper() in keywords


def _check_resubscribe_keyword(text: str) -> bool:
    keywords = {"START", "SUBSCRIBE", "LANGGAN"}
    return text.strip().upper() in keywords


async def _handle_opt_out_keyword(
    message_text: str,
    platform: str,
    customer_id: str,
    meta_client: MetaClient,
    event: MetaEvent,
    token: str,
    phone_number_id: str | None,
) -> bool:
    from halo.api.deps import _get_db_instance
    from halo.domain.blasts.dao import OptOutDAO
    from halo.domain.blasts.models import BlastOptOut

    if _check_opt_out_keyword(message_text):
        db = _get_db_instance()
        async with db.session() as session:
            dao = OptOutDAO(session)
            existing = await dao.get(customer_id, platform)
            if existing is None:
                opt_out = BlastOptOut.new(customer_id=customer_id, platform=platform)
                await dao.create(opt_out)
                logger.info("Customer %s opted out of %s blasts", customer_id, platform)

        reply = (
            "You have been unsubscribed from broadcast messages on this channel. "
            "Reply START to re-subscribe."
        )
        try:
            await meta_client.send_text(
                event.platform, event.sender_id, reply, token, phone_number_id
            )
        except MetaClientError:
            logger.debug("Opt-out confirmation send failed (non-critical)")
        return True

    if _check_resubscribe_keyword(message_text):
        db = _get_db_instance()
        async with db.session() as session:
            dao = OptOutDAO(session)
            deleted = await dao.delete(customer_id, platform)
            if deleted:
                logger.info("Customer %s re-subscribed to %s blasts", customer_id, platform)

        reply = (
            "You have been re-subscribed to broadcast messages on this channel. "
            "Reply STOP to unsubscribe."
        )
        try:
            await meta_client.send_text(
                event.platform, event.sender_id, reply, token, phone_number_id
            )
        except MetaClientError:
            logger.debug("Re-subscribe confirmation send failed (non-critical)")
        return True

    return False


async def _process_status_event(status_event: MetaStatusEvent, app_state: dict) -> None:
    from halo.api.deps import _get_db_instance
    from halo.domain.blasts.dao import BlastRecipientDAO

    db = _get_db_instance()
    session = db.session()
    try:
        dao = BlastRecipientDAO(session)
        recipient = await dao.get_by_meta_message_id(status_event.message_id)

        if recipient is not None:
            delivery_status = status_event.status
            delivered_at = None
            read_at = None
            ts = status_event.timestamp
            if delivery_status == "delivered":
                from datetime import datetime

                delivered_at = datetime.fromisoformat(ts) if ts else None
            elif delivery_status == "read":
                from datetime import datetime

                read_at = datetime.fromisoformat(ts) if ts else None

            await dao.update_delivery(
                recipient.id,
                delivery_status=delivery_status,
                delivered_at=delivered_at,
                read_at=read_at,
            )
        else:
            logger.debug(
                "Status event for non-blast message_id=%s, ignoring",
                status_event.message_id,
            )
    finally:
        await session.close()
