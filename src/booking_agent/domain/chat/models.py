from __future__ import annotations

from datetime import datetime, UTC
from enum import Enum
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import Conversation as ConversationORM
    from booking_agent.infrastructure.orm import Message as MessageORM


class Platform(str, Enum):
    WEB = "web"
    WHATSAPP = "whatsapp"
    MESSENGER = "messenger"
    INSTAGRAM = "instagram"
    TELEGRAM = "telegram"


class ConversationStatus(str, Enum):
    ACTIVE = "active"
    PENDING_HUMAN = "pending_human"
    HUMAN_ACTIVE = "human_active"
    RESOLVED = "resolved"


class MessageRole(str, Enum):
    CUSTOMER = "customer"
    ASSISTANT = "assistant"
    STAFF = "staff"


class Conversation(BaseModel):
    id: str
    customer_id: str
    platform: Platform = Platform.WEB
    platform_conversation_id: str | None = None
    status: ConversationStatus = ConversationStatus.ACTIVE
    handover_summary: str | None = None
    outlet_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        customer_id: str,
        platform: Platform = Platform.WEB,
        platform_conversation_id: str | None = None,
        outlet_id: str | None = None,
    ) -> Conversation:
        return cls(
            id=str(uuid4()),
            customer_id=customer_id,
            platform=platform,
            platform_conversation_id=platform_conversation_id,
            outlet_id=outlet_id,
        )

    def to_orm(self) -> ConversationORM:
        from booking_agent.infrastructure.orm import Conversation as ConversationORM

        return ConversationORM(
            id=self.id,
            customer_id=self.customer_id,
            platform=self.platform,
            platform_conversation_id=self.platform_conversation_id,
            status=self.status,
            handover_summary=self.handover_summary,
            outlet_id=self.outlet_id,
        )


class Message(BaseModel):
    id: str
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        conversation_id: str,
        role: MessageRole,
        content: str,
    ) -> Message:
        return cls(
            id=str(uuid4()),
            conversation_id=conversation_id,
            role=role,
            content=content,
        )

    def to_orm(self) -> MessageORM:
        from booking_agent.infrastructure.orm import Message as MessageORM

        return MessageORM(
            id=self.id,
            conversation_id=self.conversation_id,
            role=self.role,
            content=self.content,
        )
