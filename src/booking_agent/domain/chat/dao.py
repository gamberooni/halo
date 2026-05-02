from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.chat.models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
)
from booking_agent.infrastructure.orm import Conversation as ConversationORM
from booking_agent.infrastructure.orm import Message as MessageORM


@dataclass
class ConversationDAO:
    session: AsyncSession

    async def create(self, conversation: Conversation) -> Conversation:
        self.session.add(conversation.to_orm())
        await self.session.commit()
        return conversation

    async def get_by_id(self, conversation_id: str) -> Conversation | None:
        row = await self.session.get(ConversationORM, conversation_id)
        return _conversation_from_row(row) if row else None

    async def get_by_platform(
        self, platform: str, platform_conversation_id: str
    ) -> Conversation | None:
        result = await self.session.execute(
            select(ConversationORM)
            .where(ConversationORM.platform == platform)
            .where(ConversationORM.platform_conversation_id == platform_conversation_id)
        )
        row = result.scalar_one_or_none()
        return _conversation_from_row(row) if row else None

    async def list_all(self) -> list[Conversation]:
        result = await self.session.execute(
            select(ConversationORM).order_by(ConversationORM.updated_at.desc())
        )
        rows = result.scalars().all()
        return [_conversation_from_row(r) for r in rows]

    async def list_by_customer(self, customer_id: str) -> list[Conversation]:
        result = await self.session.execute(
            select(ConversationORM)
            .where(ConversationORM.customer_id == customer_id)
            .order_by(ConversationORM.created_at.desc())
        )
        rows = result.scalars().all()
        return [_conversation_from_row(r) for r in rows]

    async def list_by_status(self, status: ConversationStatus) -> list[Conversation]:
        result = await self.session.execute(
            select(ConversationORM)
            .where(ConversationORM.status == status)
            .order_by(ConversationORM.updated_at.desc())
        )
        rows = result.scalars().all()
        return [_conversation_from_row(r) for r in rows]

    async def list_by_statuses(self, statuses: list[ConversationStatus]) -> list[Conversation]:
        result = await self.session.execute(
            select(ConversationORM)
            .where(ConversationORM.status.in_(statuses))
            .order_by(ConversationORM.updated_at.desc())
        )
        rows = result.scalars().all()
        return [_conversation_from_row(r) for r in rows]

    async def list_by_statuses_filtered(
        self, statuses: list[ConversationStatus]
    ) -> list[Conversation]:
        stmt = (
            select(ConversationORM)
            .where(ConversationORM.status.in_(statuses))
            .order_by(ConversationORM.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_conversation_from_row(r) for r in rows]

    async def set_outlet(self, conversation_id: str, outlet_id: str | None) -> Conversation:
        row = await self.session.get(ConversationORM, conversation_id)
        if row is None:
            raise ValueError(f"Conversation {conversation_id} not found")
        row.outlet_id = outlet_id
        await self.session.commit()
        await self.session.refresh(row)
        return _conversation_from_row(row)

    async def list_by_outlet(self, outlet_id: str) -> list[Conversation]:
        result = await self.session.execute(
            select(ConversationORM)
            .where(ConversationORM.outlet_id == outlet_id)
            .order_by(ConversationORM.updated_at.desc())
        )
        return [_conversation_from_row(r) for r in result.scalars().all()]

    async def list_by_outlet_and_statuses(
        self, outlet_id: str, statuses: list[ConversationStatus]
    ) -> list[Conversation]:
        result = await self.session.execute(
            select(ConversationORM)
            .where(ConversationORM.outlet_id == outlet_id)
            .where(ConversationORM.status.in_(statuses))
            .order_by(ConversationORM.updated_at.desc())
        )
        return [_conversation_from_row(r) for r in result.scalars().all()]

    async def update_status(self, conversation_id: str, status: ConversationStatus) -> Conversation:
        row = await self.session.get(ConversationORM, conversation_id)
        if row is None:
            raise ValueError(f"Conversation {conversation_id} not found")
        row.status = status
        await self.session.commit()
        await self.session.refresh(row)
        return _conversation_from_row(row)

    async def set_handover_summary(self, conversation_id: str, summary: str) -> Conversation:
        row = await self.session.get(ConversationORM, conversation_id)
        if row is None:
            raise ValueError(f"Conversation {conversation_id} not found")
        row.handover_summary = summary
        await self.session.commit()
        await self.session.refresh(row)
        return _conversation_from_row(row)


@dataclass
class MessageDAO:
    session: AsyncSession

    async def create(self, message: Message) -> Message:
        self.session.add(message.to_orm())
        await self.session.commit()
        return message

    async def list_by_conversation(self, conversation_id: str) -> list[Message]:
        result = await self.session.execute(
            select(MessageORM)
            .where(MessageORM.conversation_id == conversation_id)
            .order_by(MessageORM.created_at)
        )
        rows = result.scalars().all()
        return [_message_from_row(r) for r in rows]


def _conversation_from_row(row: ConversationORM) -> Conversation:
    return Conversation(
        id=row.id,
        customer_id=row.customer_id,
        platform=row.platform,
        platform_conversation_id=row.platform_conversation_id,
        status=ConversationStatus(row.status),
        handover_summary=row.handover_summary,
        outlet_id=row.outlet_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _message_from_row(row: MessageORM) -> Message:
    return Message(
        id=row.id,
        conversation_id=row.conversation_id,
        role=MessageRole(row.role),
        content=row.content,
        created_at=row.created_at,
    )
