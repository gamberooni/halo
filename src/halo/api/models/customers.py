from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from halo.domain.chat.models import Platform
from halo.domain.customers.models import (
    Customer,
    CustomerNote,
    CustomerAIInsights,
)


class CustomerCreate(BaseModel):
    name: str
    email: str
    phone: str | None = None
    notes: str | None = None
    whatsapp_id: str | None = None
    messenger_id: str | None = None
    instagram_id: str | None = None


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
    whatsapp_id: str | None = None
    messenger_id: str | None = None
    instagram_id: str | None = None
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
            whatsapp_id=customer.whatsapp_id,
            messenger_id=customer.messenger_id,
            instagram_id=customer.instagram_id,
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


class MergePreviewRequest(BaseModel):
    primary_id: str
    linked_id: str


class MergeExecuteRequest(BaseModel):
    primary_id: str
    linked_id: str


class MergeFlagRequest(BaseModel):
    primary_id: str
    suspected_id: str


class CustomerProfileOut(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None = None


class MergePreviewOut(BaseModel):
    primary: CustomerProfileOut
    linked: CustomerProfileOut
    appointments: int
    conversations: int
    notes: int
    blasts: int


class CustomerLinkOut(BaseModel):
    id: str
    primary_customer_id: str
    linked_customer_id: str
    linked_by: str | None = None
    created_at: datetime

    @classmethod
    def from_domain(cls, link) -> CustomerLinkOut:
        return cls(
            id=link.id,
            primary_customer_id=link.primary_customer_id,
            linked_customer_id=link.linked_customer_id,
            linked_by=link.linked_by,
            created_at=link.created_at,
        )


class MergeSuggestionOut(BaseModel):
    id: str
    customer_id: str
    suspected_customer_id: str
    source: str
    created_at: datetime
    dismissed_at: datetime | None = None
    dismissed_permanently: bool = False
    primary_profile: CustomerProfileOut | None = None
    suspected_profile: CustomerProfileOut | None = None


class MergeDismissRequest(BaseModel):
    permanently: bool = False


class MergeScanResult(BaseModel):
    added: int


class CustomerSearchOut(CustomerOut):
    linked_to: dict | None = None

    @classmethod
    def from_domain_with_link(
        cls, customer: Customer, linked_to: dict | None = None
    ) -> CustomerSearchOut:
        return cls(
            id=customer.id,
            name=customer.name,
            email=customer.email,
            phone=customer.phone,
            notes=customer.notes,
            is_active=customer.is_active,
            preferred_channel=customer.preferred_channel,
            preferred_channel_manual=customer.preferred_channel_manual,
            whatsapp_id=customer.whatsapp_id,
            messenger_id=customer.messenger_id,
            instagram_id=customer.instagram_id,
            created_at=customer.created_at,
            updated_at=customer.updated_at,
            linked_to=linked_to,
        )
