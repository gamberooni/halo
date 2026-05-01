from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from booking_agent.domain.chat.models import Conversation, Message


class ConversationCreateRequest(BaseModel):
    customer_id: str
    name: str
    email: str
    platform: str = "web"
    platform_conversation_id: str | None = None


class ConversationOut(BaseModel):
    id: str
    customer_id: str
    customer_name: str | None
    customer_email: str | None = None
    customer_phone: str | None = None
    platform: str
    platform_conversation_id: str | None
    status: str
    handover_summary: str | None
    outlet_id: str | None = None
    outlet_name: str | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(
        cls,
        conv: Conversation,
        customer_name: str | None = None,
        customer_email: str | None = None,
        customer_phone: str | None = None,
        outlet_name: str | None = None,
    ) -> ConversationOut:
        return cls(
            id=conv.id,
            customer_id=conv.customer_id,
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            platform=conv.platform,
            platform_conversation_id=conv.platform_conversation_id,
            status=conv.status,
            handover_summary=conv.handover_summary,
            outlet_id=conv.outlet_id,
            outlet_name=outlet_name,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
        )


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime

    @classmethod
    def from_domain(cls, msg: Message) -> MessageOut:
        return cls(
            id=msg.id,
            conversation_id=msg.conversation_id,
            role=msg.role,
            content=msg.content,
            created_at=msg.created_at,
        )


class ChatMessageRequest(BaseModel):
    conversation_id: str
    content: str


class ChatMessageResponse(BaseModel):
    message: MessageOut
    reply: MessageOut


class ConversationRerouteRequest(BaseModel):
    outlet_id: str | None = None
