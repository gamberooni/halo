from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from booking_agent.domain.chat.models import Platform
from booking_agent.domain.customers.models import (
    Customer,
    CustomerNote,
    CustomerAIInsights,
)


class CustomerCreate(BaseModel):
    name: str
    email: str
    phone: str | None = None
    notes: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    preferred_channel: Platform | None = None
    clear_preferred_channel: bool = False


class CustomerOut(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None
    notes: str | None = None
    is_active: bool
    preferred_channel: Platform | None = None
    preferred_channel_manual: bool = False
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, customer: Customer) -> CustomerOut:
        return cls(
            id=customer.id,
            name=customer.name,
            email=customer.email,
            phone=customer.phone,
            notes=customer.notes,
            is_active=customer.is_active,
            preferred_channel=customer.preferred_channel,
            preferred_channel_manual=customer.preferred_channel_manual,
            created_at=customer.created_at,
            updated_at=customer.updated_at,
        )


class CustomerNoteCreate(BaseModel):
    content: str


class CustomerNoteUpdate(BaseModel):
    content: str


class CustomerNoteOut(BaseModel):
    id: str
    customer_id: str
    content: str
    author_name: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, note: CustomerNote, author_name: str | None = None) -> CustomerNoteOut:
        return cls(
            id=note.id,
            customer_id=note.customer_id,
            content=note.content,
            author_name=author_name,
            created_at=note.created_at,
            updated_at=note.updated_at,
        )


class CustomerInsightsOut(BaseModel):
    insights: dict
    generated_at: datetime

    @classmethod
    def from_domain(cls, record: CustomerAIInsights) -> CustomerInsightsOut:
        return cls(insights=record.insights, generated_at=record.generated_at)
