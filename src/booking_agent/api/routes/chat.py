from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.api.deps import get_chat_service, get_db, require_staff, require_admin
from booking_agent.api._escalation import handle_escalation
from booking_agent.agent.guardrails import check_input, scrub_output, REDIRECT_MESSAGE
from booking_agent.api.models.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ConversationCreateRequest,
    ConversationOut,
    ConversationRerouteRequest,
    MessageOut,
)
from booking_agent.domain.auth.models import User
from booking_agent.domain.chat.models import ConversationStatus, MessageRole, Platform
from booking_agent.domain.chat.service import ChatService
from booking_agent.domain.customers.dao import CustomerDAO
from booking_agent.infrastructure.orm import Outlet as OutletORM
from booking_agent.settings import settings as _settings

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/conversations", dependencies=[Depends(require_staff)])
async def list_conversations(
    status: str | None = Query(None, description="Comma-separated conversation statuses"),
    customer_id: str | None = Query(None, description="Filter by customer ID"),
    chat_svc: ChatService = Depends(get_chat_service),
    session: AsyncSession = Depends(get_db),
) -> list[ConversationOut]:
    if customer_id is not None:
        conversations = await chat_svc.list_by_customer(customer_id)
        if status is not None:
            statuses = {ConversationStatus(s.strip()) for s in status.split(",")}
            conversations = [c for c in conversations if c.status in statuses]
    elif status is not None:
        statuses = [ConversationStatus(s.strip()) for s in status.split(",")]
        conversations = await chat_svc.list_by_statuses_filtered(statuses)
    else:
        conversations = await chat_svc.list_all()

    # Resolve outlet names in a single batch query
    outlet_ids = {c.outlet_id for c in conversations if c.outlet_id}
    outlet_map: dict[str, str] = {}
    if outlet_ids:
        from sqlalchemy import select

        res = await session.execute(select(OutletORM).where(OutletORM.id.in_(outlet_ids)))
        for o in res.scalars().all():
            outlet_map[o.id] = o.name

    customer_dao = CustomerDAO(session=session)
    results = []
    for conv in conversations:
        customer = await customer_dao.get_by_id(conv.customer_id)
        results.append(
            ConversationOut.from_domain(
                conv,
                customer_name=customer.name if customer else None,
                customer_email=customer.email if customer else None,
                customer_phone=customer.phone if customer else None,
                outlet_name=outlet_map.get(conv.outlet_id) if conv.outlet_id else None,
            )
        )
    return results


@router.post("/conversations", status_code=201)
async def create_conversation(
    body: ConversationCreateRequest,
    chat_svc: ChatService = Depends(get_chat_service),
) -> ConversationOut:
    conversation = await chat_svc.get_or_create_conversation(
        customer_id=body.customer_id,
        platform=body.platform,
        platform_conversation_id=body.platform_conversation_id,
    )
    return ConversationOut.from_domain(conversation)


@router.patch(
    "/conversations/{conversation_id}/outlet",
    dependencies=[Depends(require_admin)],
)
async def reroute_conversation(
    conversation_id: str,
    body: ConversationRerouteRequest,
    chat_svc: ChatService = Depends(get_chat_service),
    session: AsyncSession = Depends(get_db),
) -> ConversationOut:
    try:
        conversation = await chat_svc.set_outlet(conversation_id, body.outlet_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    outlet_name: str | None = None
    if conversation.outlet_id:
        outlet_row = await session.get(OutletORM, conversation.outlet_id)
        outlet_name = outlet_row.name if outlet_row else None

    return ConversationOut.from_domain(conversation, outlet_name=outlet_name)


@router.post("/message")
async def send_message(
    body: ChatMessageRequest,
    request: Request,
    chat_svc: ChatService = Depends(get_chat_service),
) -> ChatMessageResponse:
    conversation = await chat_svc.get_conversation(body.conversation_id)

    if conversation.status == ConversationStatus.PENDING_HUMAN:
        raise HTTPException(status_code=400, detail="Conversation is pending human assistance")
    if conversation.status == ConversationStatus.HUMAN_ACTIVE:
        raise HTTPException(status_code=400, detail="Conversation is being handled by staff")
    if conversation.status == ConversationStatus.RESOLVED:
        raise HTTPException(status_code=400, detail="Conversation is resolved")

    guard_result = check_input(body.content, _settings.guardrails)
    if guard_result.blocked:
        customer_msg = await chat_svc.add_message(
            conversation_id=body.conversation_id,
            role=MessageRole.CUSTOMER,
            content=body.content,
        )
        reply_text = REDIRECT_MESSAGE
        assistant_msg = await chat_svc.add_message(
            conversation_id=body.conversation_id,
            role=MessageRole.ASSISTANT,
            content=reply_text,
        )
        return ChatMessageResponse(
            message=MessageOut.from_domain(customer_msg),
            reply=MessageOut.from_domain(assistant_msg),
        )

    customer_msg = await chat_svc.add_message(
        conversation_id=body.conversation_id,
        role=MessageRole.CUSTOMER,
        content=body.content,
    )

    from booking_agent.domain.chat.service import messages_to_pydantic_ai

    history = await chat_svc.get_history(body.conversation_id)
    agent_history = messages_to_pydantic_ai(history)

    agent = getattr(request.app.state, "agent", None)
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not available")

    from booking_agent.deps import BookingDeps
    from booking_agent.domain.appointments.service import AppointmentService
    from booking_agent.domain.availability.service import AvailabilityService
    from booking_agent.domain.smart_booking.service import SmartBookingService
    from booking_agent.settings import settings as app_settings
    from zoneinfo import ZoneInfo

    booking_svc = AppointmentService(session=chat_svc.session)
    avail_svc = AvailabilityService(session=chat_svc.session)
    smart_svc = SmartBookingService(session=chat_svc.session)
    deps = BookingDeps(
        booking=booking_svc,
        availability=avail_svc,
        smart_booking=smart_svc,
        session=chat_svc.session,
        timezone=ZoneInfo(app_settings.timezone),
        outlet_id=conversation.outlet_id,
    )

    try:
        result = await agent.run(body.content, deps=deps, message_history=agent_history)
        reply_text = result.output
    except Exception:
        reply_text = "I'm sorry, I encountered an error. Please try again."

    if reply_text.startswith("ESCALATE_TO_HUMAN:"):
        reason = reply_text[len("ESCALATE_TO_HUMAN:") :]
        await handle_escalation(body.conversation_id, reason, chat_svc, request.app.state)
        reply_text = "I've connected you with our team. A staff member will be with you shortly."

    # Detect if the customer explicitly mentioned a known outlet by name.
    # If so, reroute the conversation to that outlet (if different) and
    # prepend a routing acknowledgement to the reply.
    from booking_agent.domain.chat.service import detect_outlet_in_message
    from booking_agent.infrastructure.orm import Outlet as OutletORM

    detected_outlet_id = await detect_outlet_in_message(body.content, chat_svc.session)
    if detected_outlet_id is not None and detected_outlet_id != conversation.outlet_id:
        await chat_svc.set_outlet(body.conversation_id, detected_outlet_id)
        # Resolve the outlet name for the acknowledgement
        outlet_row = await chat_svc.session.get(OutletORM, detected_outlet_id)
        outlet_name = outlet_row.name if outlet_row else "the requested branch"
        ack = (
            f"I see you're enquiring about our {outlet_name} branch — "
            f"I'll route you to their team. "
        )
        reply_text = ack + reply_text

    assistant_msg = await chat_svc.add_message(
        conversation_id=body.conversation_id,
        role=MessageRole.ASSISTANT,
        content=scrub_output(reply_text, _settings.guardrails),
    )

    return ChatMessageResponse(
        message=MessageOut.from_domain(customer_msg),
        reply=MessageOut.from_domain(assistant_msg),
    )


@router.get("/conversations/{conversation_id}/messages", dependencies=[Depends(require_staff)])
async def get_messages(
    conversation_id: str,
    chat_svc: ChatService = Depends(get_chat_service),
) -> list[MessageOut]:
    messages = await chat_svc.get_history(conversation_id)
    return [MessageOut.from_domain(m) for m in messages]


@router.post("/staff-message")
async def staff_message(
    body: ChatMessageRequest,
    request: Request,
    user: User = Depends(require_staff),
    chat_svc: ChatService = Depends(get_chat_service),
) -> MessageOut:
    try:
        conversation = await chat_svc.get_conversation(body.conversation_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Conversation not found") from None

    await _verify_conversation_outlet_access(conversation, user)

    if conversation.status == ConversationStatus.RESOLVED:
        raise HTTPException(status_code=400, detail="Conversation is resolved")

    if conversation.status in (
        ConversationStatus.PENDING_HUMAN,
        ConversationStatus.ACTIVE,
    ):
        await chat_svc.update_status(body.conversation_id, ConversationStatus.HUMAN_ACTIVE)

    msg = await chat_svc.add_message(
        conversation_id=body.conversation_id,
        role=MessageRole.STAFF,
        content=body.content,
    )

    active_connections: dict = request.app.state.active_connections
    ws = active_connections.get(body.conversation_id)
    if ws is not None:
        try:
            await ws.send_json(
                {
                    "role": "staff",
                    "content": body.content,
                }
            )
        except Exception:
            pass

    if conversation.platform != Platform.WEB:
        asyncio.create_task(
            _bridge_staff_reply_to_meta(
                body.content,
                conversation.platform,
                conversation.platform_conversation_id,
                request.app.state,
            )
        )

    return MessageOut.from_domain(msg)


async def _bridge_staff_reply_to_meta(
    text: str,
    platform: Platform,
    platform_conversation_id: str | None,
    app_state,
) -> None:
    from booking_agent.settings import settings as app_settings

    if platform_conversation_id is None or app_settings.meta is None:
        return

    meta_client = getattr(app_state, "meta_client", None)
    if meta_client is None:
        return

    phone_number_id = None
    token = None
    for page_id, t in app_settings.meta.page_access_tokens.items():
        token = t
        phone_number_id = app_settings.meta.phone_number_ids.get(page_id)
        break

    if token is None:
        return

    from booking_agent.integrations.meta.client import MetaClientError

    try:
        await meta_client.send_text(
            platform, platform_conversation_id, text, token, phone_number_id
        )
    except MetaClientError:
        import logging

        logging.getLogger(__name__).exception("Failed to bridge staff reply to Meta")


@router.post("/conversations/{conversation_id}/return-to-agent")
async def return_to_agent(
    conversation_id: str,
    user: User = Depends(require_staff),
    chat_svc: ChatService = Depends(get_chat_service),
) -> ConversationOut:
    try:
        conversation = await chat_svc.get_conversation(conversation_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Conversation not found") from None

    await _verify_conversation_outlet_access(conversation, user)

    conversation = await chat_svc.update_status(conversation_id, ConversationStatus.ACTIVE)
    await chat_svc.add_message(
        conversation_id=conversation_id,
        role=MessageRole.ASSISTANT,
        content="You're now back with our booking assistant.",
    )
    return ConversationOut.from_domain(conversation)


@router.post("/conversations/{conversation_id}/resolve")
async def resolve_conversation(
    conversation_id: str,
    request: Request,
    user: User = Depends(require_staff),
    chat_svc: ChatService = Depends(get_chat_service),
) -> ConversationOut:
    try:
        conversation = await chat_svc.get_conversation(conversation_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Conversation not found") from None

    await _verify_conversation_outlet_access(conversation, user)

    if conversation.status == ConversationStatus.RESOLVED:
        raise HTTPException(status_code=400, detail="Conversation is already resolved")

    # Notify the customer over their live WebSocket before closing.
    active_connections: dict = request.app.state.active_connections
    ws = active_connections.get(conversation_id)
    if ws is not None:
        try:
            await ws.send_json(
                {
                    "type": "delta",
                    "content": (
                        "This conversation has been resolved by a staff member. Thank you."
                    ),
                }
            )
            await ws.send_json({"type": "done"})
            await ws.close(code=4000, reason="Conversation resolved by staff")
        except Exception:
            pass

    conversation = await chat_svc.update_status(conversation_id, ConversationStatus.RESOLVED)

    # Fire-and-forget: regenerate AI insights for this customer
    from booking_agent.domain.customers.insights import CustomerInsightsService
    from booking_agent.api.deps import get_db

    async def _regen_insights() -> None:
        try:
            async for session in get_db():
                svc = CustomerInsightsService(session=session)
                await svc.refresh_insights(conversation.customer_id)
        except Exception:
            pass

    asyncio.create_task(_regen_insights())

    async def _send_reengagement() -> None:
        try:
            async for session in get_db():
                from booking_agent.domain.customers.dao import CustomerDAO

                customer = await CustomerDAO(session).get_by_id(conversation.customer_id)
                if customer:
                    from booking_agent.integrations.meta._templates import (
                        _send_re_engagement_template,
                    )

                    await _send_re_engagement_template(customer)
        except Exception:
            pass

    asyncio.create_task(_send_reengagement())

    return ConversationOut.from_domain(conversation)


async def _verify_conversation_outlet_access(conversation, user: User) -> None:
    if user.role == "admin":
        return
    if user.role == "outlet_admin" and conversation.outlet_id:
        if conversation.outlet_id not in user.outlet_ids:
            raise HTTPException(
                status_code=403,
                detail="You do not have access to this conversation",
            )
