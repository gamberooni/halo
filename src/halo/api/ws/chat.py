from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, UTC
from zoneinfo import ZoneInfo

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.responses import Response

from halo.api._escalation import handle_escalation
from halo.agent.guardrails import check_input, scrub_output, REDIRECT_MESSAGE
from halo.deps import BookingDeps
from halo.domain.appointments.service import AppointmentService
from halo.domain.availability.service import AvailabilityService
from halo.domain.chat.models import ConversationStatus, MessageRole
from halo.domain.chat.service import ChatService, messages_to_pydantic_ai
from halo.domain.smart_booking.service import SmartBookingService
from halo.settings import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_IDLE_CHECK_INTERVAL = 60


def _get_chat_service_for_ws() -> ChatService:
    from halo.api.deps import _get_db_instance

    db = _get_db_instance()
    session = db.session()
    return ChatService(session=session)


async def _check_idle_timeout(
    conversation_id: str,
    chat_svc: ChatService,
    websocket: WebSocket,
    idle_timeout_s: float,
    warning_threshold_s: float,
    warning_sent: bool,
) -> tuple[bool, bool]:
    """Handle an idle timeout tick; return (should_break, updated_warning_sent).

    Resolves the conversation and closes the WebSocket when the full idle timeout
    elapses, or sends a single warning when the warning threshold is crossed.
    Returns (True, _) to signal the caller should exit the receive loop.
    """
    try:
        conv = await chat_svc.get_conversation(conversation_id)
    except ValueError:
        return True, warning_sent

    if conv.status != ConversationStatus.ACTIVE:
        return False, False

    idle_s = (datetime.now(UTC) - conv.updated_at).total_seconds()

    if idle_s >= idle_timeout_s:
        close_msg = (
            "This session has been closed due to inactivity. "
            "Feel free to start a new conversation anytime."
        )
        await chat_svc.add_message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=close_msg,
        )
        await chat_svc.update_status(conversation_id, ConversationStatus.RESOLVED)
        await websocket.send_json({"type": "delta", "content": close_msg})
        await websocket.send_json({"type": "done"})
        await websocket.close(code=4000, reason="Session closed due to inactivity")
        return True, warning_sent

    if idle_s >= warning_threshold_s and not warning_sent:
        mins_left = settings.chat.idle_warning_minutes
        warn_msg = (
            f"This session will close in {mins_left} "
            f"minute{'s' if mins_left != 1 else ''} due to inactivity. "
            f"Send a message to keep it open."
        )
        await chat_svc.add_message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=warn_msg,
        )
        await websocket.send_json({"type": "delta", "content": warn_msg})
        await websocket.send_json({"type": "done"})
        return False, True

    return False, warning_sent


async def _check_rate_limit(
    data: str,
    calls_this_minute: int,
    window_start: float,
    websocket: WebSocket,
) -> tuple[bool, int, float]:
    """Enforce per-minute rate and message-size limits.

    Returns (blocked, updated_calls, updated_window_start). When blocked is True
    the caller must skip processing and continue the receive loop.
    """
    if len(data) > settings.ws_max_message_bytes:
        await websocket.send_json({"type": "error", "content": "Message too long."})
        return True, calls_this_minute, window_start

    now = time.monotonic()
    if now - window_start > 60:
        calls_this_minute = 0
        window_start = now

    calls_this_minute += 1
    if calls_this_minute > settings.ws_max_calls_per_minute:
        await websocket.send_json(
            {"type": "error", "content": "Too many messages. Please wait a moment."}
        )
        await websocket.send_json({"type": "done"})
        return True, calls_this_minute, window_start

    return False, calls_this_minute, window_start


@router.websocket("/ws/chat/{conversation_id}")
async def websocket_chat(websocket: WebSocket, conversation_id: str) -> None:
    chat_svc = _get_chat_service_for_ws()

    try:
        conversation = await chat_svc.get_conversation(conversation_id)
    except ValueError:
        await chat_svc.session.close()
        await websocket.send_denial_response(Response(status_code=404))
        return

    if conversation.status == ConversationStatus.RESOLVED:
        await websocket.accept()
        await websocket.close(code=4000, reason="Conversation is resolved")
        await chat_svc.session.close()
        return

    await websocket.accept()

    active_connections = websocket.app.state.active_connections
    active_connections[conversation_id] = websocket

    booking_svc = AppointmentService(session=chat_svc.session)
    avail_svc = AvailabilityService(session=chat_svc.session)
    smart_svc = SmartBookingService(session=chat_svc.session)
    deps = BookingDeps(
        booking=booking_svc,
        availability=avail_svc,
        smart_booking=smart_svc,
        session=chat_svc.session,
        timezone=ZoneInfo(settings.timezone),
        outlet_id=conversation.outlet_id,
        conversation_id=conversation_id,
    )

    calls_this_minute = 0
    window_start = time.monotonic()
    warning_sent = False

    idle_timeout_s = settings.chat.idle_timeout_minutes * 60
    warning_threshold_s = (
        settings.chat.idle_timeout_minutes - settings.chat.idle_warning_minutes
    ) * 60

    try:
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=_IDLE_CHECK_INTERVAL,
                )
            except TimeoutError:
                should_break, warning_sent = await _check_idle_timeout(
                    conversation_id,
                    chat_svc,
                    websocket,
                    idle_timeout_s,
                    warning_threshold_s,
                    warning_sent,
                )
                if should_break:
                    break
                continue

            warning_sent = False

            rate_blocked, calls_this_minute, window_start = await _check_rate_limit(
                data, calls_this_minute, window_start, websocket
            )
            if rate_blocked:
                continue

            guard_result = check_input(data, settings.guardrails)
            if guard_result.blocked:
                await chat_svc.add_message(
                    conversation_id=conversation_id,
                    role=MessageRole.CUSTOMER,
                    content=data,
                )
                await websocket.send_json({"type": "delta", "content": REDIRECT_MESSAGE})
                await websocket.send_json({"type": "done"})
                continue

            conversation = await chat_svc.get_conversation(conversation_id)

            if conversation.status == ConversationStatus.PENDING_HUMAN:
                await chat_svc.add_message(
                    conversation_id=conversation_id,
                    role=MessageRole.CUSTOMER,
                    content=data,
                )
                await websocket.send_json(
                    {
                        "type": "delta",
                        "content": "Your request is being reviewed by our team. Please hold.",
                    }
                )
                await websocket.send_json({"type": "done"})
                continue

            if conversation.status == ConversationStatus.HUMAN_ACTIVE:
                await chat_svc.add_message(
                    conversation_id=conversation_id,
                    role=MessageRole.CUSTOMER,
                    content=data,
                )
                await websocket.send_json(
                    {
                        "type": "delta",
                        "content": "A team member is handling your request.",
                    }
                )
                await websocket.send_json({"type": "done"})
                continue

            if conversation.status == ConversationStatus.RESOLVED:
                await websocket.close(code=4000, reason="Conversation resolved")
                break

            await chat_svc.add_message(
                conversation_id=conversation_id,
                role=MessageRole.CUSTOMER,
                content=data,
            )

            history = await chat_svc.get_history(conversation_id)
            agent_history = messages_to_pydantic_ai(history)

            agent = getattr(websocket.app.state, "agent", None)
            if agent is None:
                await websocket.send_json(
                    {
                        "type": "error",
                        "content": "Service unavailable. Please try again later.",
                    }
                )
                await websocket.send_json({"type": "done"})
                continue

            reply_text = ""
            try:
                async with agent.run_stream(
                    data, deps=deps, message_history=agent_history
                ) as streamed:
                    async for chunk in streamed.stream_text(delta=True):
                        reply_text += chunk
                        await websocket.send_json(
                            {
                                "type": "delta",
                                "content": chunk,
                            }
                        )

                if reply_text.startswith("ESCALATE_TO_HUMAN:"):
                    reason = reply_text[len("ESCALATE_TO_HUMAN:") :]
                    await handle_escalation(conversation_id, reason, chat_svc, websocket.app.state)
                    reply_text = (
                        "I've connected you with our team. A staff member will be with you shortly."
                    )

            except (TimeoutError, Exception):
                logger.exception("Agent error in conversation %s", conversation_id)
                reply_text = "Sorry, something went wrong. Please try again."
                await websocket.send_json(
                    {
                        "type": "error",
                        "content": reply_text,
                    }
                )

            from halo.domain.chat.service import detect_outlet_in_message
            from halo.infrastructure.orm import Outlet as OutletORM

            detected_outlet_id = await detect_outlet_in_message(data, chat_svc.session)
            if detected_outlet_id is not None and detected_outlet_id != conversation.outlet_id:
                await chat_svc.set_outlet(conversation_id, detected_outlet_id)
                deps.outlet_id = detected_outlet_id
                outlet_row = await chat_svc.session.get(OutletORM, detected_outlet_id)
                outlet_name = outlet_row.name if outlet_row else "the requested branch"
                ack = (
                    f"\n\nI see you're enquiring about our {outlet_name} branch — "
                    f"I'll route you to their team."
                )
                reply_text += ack

            await chat_svc.add_message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=scrub_output(reply_text, settings.guardrails),
            )
            await websocket.send_json({"type": "done"})

    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("Unhandled error in WS handler for conversation %s", conversation_id)
    finally:
        active_connections.pop(conversation_id, None)
        await chat_svc.session.close()
