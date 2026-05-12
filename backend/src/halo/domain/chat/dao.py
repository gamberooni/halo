from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.chat.models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
)
from halo.exceptions import NotFoundError
from halo.infrastructure.orm import Conversation as ConversationORM
from halo.infrastructure.orm import Message as MessageORM
from halo.infrastructure.orm import Appointment as AppointmentORM
from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM
from halo.infrastructure.orm import Outlet as OutletORM


@dataclass
class ConversationDAO:
    """CRUD operations for chat conversations."""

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

    async def set_outlet(self, conversation_id: str, outlet_id: str | None) -> Conversation:
        row = await self.session.get(ConversationORM, conversation_id)
        if row is None:
            raise NotFoundError(f"Conversation {conversation_id} not found")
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
            raise NotFoundError(f"Conversation {conversation_id} not found")
        row.status = status
        await self.session.commit()
        await self.session.refresh(row)
        return _conversation_from_row(row)

    async def set_handover_summary(self, conversation_id: str, summary: str) -> Conversation:
        row = await self.session.get(ConversationORM, conversation_id)
        if row is None:
            raise NotFoundError(f"Conversation {conversation_id} not found")
        row.handover_summary = summary
        await self.session.commit()
        await self.session.refresh(row)
        return _conversation_from_row(row)

    async def resolve_outlet_for_customer(self, customer_id: str) -> str | None:
        """Return the outlet_id from the customer's most recent confirmed appointment."""
        result = await self.session.execute(
            select(AppointmentORM)
            .where(AppointmentORM.customer_id == customer_id)
            .where(AppointmentORM.status == "confirmed")
            .order_by(AppointmentORM.start_time.desc())
            .limit(1)
        )
        appt = result.scalar_one_or_none()
        if appt is None or appt.employee_id is None:
            return None
        outlet_result = await self.session.execute(
            select(EmployeeOutletORM.outlet_id)
            .where(EmployeeOutletORM.employee_id == appt.employee_id)
            .limit(1)
        )
        row = outlet_result.one_or_none()
        return row[0] if row else None

    async def find_outlet_by_name_in_content(self, content: str) -> str | None:
        """Return an outlet_id if the message explicitly names a known active outlet."""
        result = await self.session.execute(select(OutletORM).where(OutletORM.is_active.is_(True)))
        outlets = result.scalars().all()
        content_lower = content.lower()
        for outlet in outlets:
            if outlet.name.lower() in content_lower:
                return outlet.id
        return None

    async def resolve_filter_recipients(
        self,
        platform: str,
        filter_criteria: dict,
    ) -> set[str]:
        """Return customer IDs matching the given blast filter criteria."""
        stmt = select(distinct(ConversationORM.customer_id)).where(
            ConversationORM.platform == platform
        )
        service_id: str | None = filter_criteria.get("service_id")
        booked_after: str | None = filter_criteria.get("booked_after")
        booked_before: str | None = filter_criteria.get("booked_before")
        if service_id or booked_after or booked_before:
            stmt = stmt.join(
                AppointmentORM,
                ConversationORM.customer_id == AppointmentORM.customer_id,
            )
            if service_id:
                stmt = stmt.where(AppointmentORM.service_id == service_id)
            if booked_after:
                stmt = stmt.where(AppointmentORM.start_time >= datetime.fromisoformat(booked_after))
            if booked_before:
                stmt = stmt.where(
                    AppointmentORM.start_time <= datetime.fromisoformat(booked_before)
                )
        result = await self.session.execute(stmt)
        return set(result.scalars().all())

    async def get_platform_conversation_id(
        self,
        customer_id: str,
        platform: str,
    ) -> str | None:
        """Return the platform_conversation_id for a customer on a given platform."""
        stmt = (
            select(ConversationORM.platform_conversation_id)
            .where(ConversationORM.customer_id == customer_id)
            .where(ConversationORM.platform == platform)
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


@dataclass
class MessageDAO:
    """CRUD operations for chat messages."""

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
