from __future__ import annotations

from dataclasses import dataclass, field

from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.chat.dao import ConversationDAO, MessageDAO
from booking_agent.domain.chat.models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
    Platform,
)


async def _resolve_outlet_for_customer(customer_id: str, session: AsyncSession) -> str | None:
    """Return the outlet_id from the customer's most recent confirmed appointment."""
    from booking_agent.infrastructure.orm import Appointment as AppointmentORM
    from booking_agent.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM

    result = await session.execute(
        select(AppointmentORM)
        .where(AppointmentORM.customer_id == customer_id)
        .where(AppointmentORM.status == "confirmed")
        .order_by(AppointmentORM.start_time.desc())
        .limit(1)
    )
    appt = result.scalar_one_or_none()
    if appt is None or appt.employee_id is None:
        return None
    outlet_result = await session.execute(
        select(EmployeeOutletORM.outlet_id)
        .where(EmployeeOutletORM.employee_id == appt.employee_id)
        .limit(1)
    )
    row = outlet_result.one_or_none()
    return row[0] if row else None


async def detect_outlet_in_message(content: str, session: AsyncSession) -> str | None:
    """Return an outlet_id if the message explicitly names a known outlet."""
    from booking_agent.infrastructure.orm import Outlet as OutletORM

    result = await session.execute(select(OutletORM).where(OutletORM.is_active.is_(True)))
    outlets = result.scalars().all()
    content_lower = content.lower()
    for outlet in outlets:
        if outlet.name.lower() in content_lower:
            return outlet.id
    return None


@dataclass
class ChatService:
    session: AsyncSession
    _conv_dao: ConversationDAO = field(init=False)
    _msg_dao: MessageDAO = field(init=False)

    def __post_init__(self) -> None:
        self._conv_dao = ConversationDAO(self.session)
        self._msg_dao = MessageDAO(self.session)

    async def get_or_create_conversation(
        self,
        customer_id: str,
        platform: str = "web",
        platform_conversation_id: str | None = None,
    ) -> Conversation:
        if platform_conversation_id is not None:
            existing = await self._conv_dao.get_by_platform(platform, platform_conversation_id)
            if existing is not None:
                return existing
        outlet_id = await _resolve_outlet_for_customer(customer_id, self.session)
        conversation = Conversation.new(
            customer_id=customer_id,
            platform=Platform(platform),
            platform_conversation_id=platform_conversation_id,
            outlet_id=outlet_id,
        )
        return await self._conv_dao.create(conversation)

    async def set_outlet(self, conversation_id: str, outlet_id: str | None) -> Conversation:
        return await self._conv_dao.set_outlet(conversation_id, outlet_id)

    async def list_by_outlet(self, outlet_id: str) -> list[Conversation]:
        return await self._conv_dao.list_by_outlet(outlet_id)

    async def list_by_outlet_and_statuses(
        self, outlet_id: str, statuses: list[ConversationStatus]
    ) -> list[Conversation]:
        return await self._conv_dao.list_by_outlet_and_statuses(outlet_id, statuses)

    async def add_message(
        self,
        conversation_id: str,
        role: MessageRole,
        content: str,
    ) -> Message:
        message = Message.new(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )
        return await self._msg_dao.create(message)

    async def get_history(self, conversation_id: str) -> list[Message]:
        return await self._msg_dao.list_by_conversation(conversation_id)

    async def get_conversation(self, conversation_id: str) -> Conversation:
        conversation = await self._conv_dao.get_by_id(conversation_id)
        if conversation is None:
            raise ValueError(f"Conversation {conversation_id} not found")
        return conversation

    async def update_status(self, conversation_id: str, status: ConversationStatus) -> Conversation:
        return await self._conv_dao.update_status(conversation_id, status)

    async def set_handover_summary(self, conversation_id: str, summary: str) -> Conversation:
        return await self._conv_dao.set_handover_summary(conversation_id, summary)

    async def list_all(self) -> list[Conversation]:
        return await self._conv_dao.list_all()

    async def list_pending(self) -> list[Conversation]:
        pending = await self._conv_dao.list_by_status(ConversationStatus.PENDING_HUMAN)
        active_human = await self._conv_dao.list_by_status(ConversationStatus.HUMAN_ACTIVE)
        return pending + active_human

    async def list_by_statuses(self, statuses: list[ConversationStatus]) -> list[Conversation]:
        return await self._conv_dao.list_by_statuses(statuses)

    async def list_by_statuses_filtered(
        self, statuses: list[ConversationStatus]
    ) -> list[Conversation]:
        return await self._conv_dao.list_by_statuses_filtered(statuses)

    async def list_by_customer(self, customer_id: str) -> list[Conversation]:
        return await self._conv_dao.list_by_customer(customer_id)


def messages_to_pydantic_ai(messages: list[Message]) -> list[ModelMessage]:
    result: list[ModelMessage] = []
    for msg in messages:
        if msg.role == MessageRole.STAFF:
            continue
        if msg.role == MessageRole.CUSTOMER:
            if result and isinstance(result[-1], ModelRequest):
                continue
            result.append(ModelRequest(parts=[UserPromptPart(content=msg.content)]))
        elif msg.role == MessageRole.ASSISTANT:
            if result and isinstance(result[-1], ModelResponse):
                continue
            result.append(ModelResponse(parts=[TextPart(content=msg.content)]))
    return result
