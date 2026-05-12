from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

from halo.domain.chat.models import Platform

if TYPE_CHECKING:
    from halo.infrastructure.orm import Customer as CustomerORM
    from halo.infrastructure.orm import CustomerNote as CustomerNoteORM
    from halo.infrastructure.orm import (
        CustomerAIInsights as CustomerAIInsightsORM,
    )
    from halo.infrastructure.orm import CustomerLink as CustomerLinkORM


class Customer(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None = None
    notes: str | None = None
    is_active: bool = True
    preferred_channel: Platform | None = None
    preferred_channel_manual: bool = False
    whatsapp_id: str | None = None
    messenger_id: str | None = None
    instagram_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        name: str,
        email: str,
        phone: str | None = None,
        notes: str | None = None,
        preferred_channel: Platform | None = None,
        preferred_channel_manual: bool = False,
        whatsapp_id: str | None = None,
        messenger_id: str | None = None,
        instagram_id: str | None = None,
    ) -> Customer:
        return cls(
            id=str(uuid4()),
            name=name,
            email=email,
            phone=phone,
            notes=notes,
            preferred_channel=preferred_channel,
            preferred_channel_manual=preferred_channel_manual,
            whatsapp_id=whatsapp_id,
            messenger_id=messenger_id,
            instagram_id=instagram_id,
        )

    def to_orm(self) -> CustomerORM:
        from halo.infrastructure.orm import Customer as CustomerORM

        return CustomerORM(
            id=self.id,
            name=self.name,
            email=self.email,
            phone=self.phone,
            notes=self.notes,
            is_active=self.is_active,
            preferred_channel=self.preferred_channel,
            preferred_channel_manual=self.preferred_channel_manual,
            whatsapp_id=self.whatsapp_id,
            messenger_id=self.messenger_id,
            instagram_id=self.instagram_id,
        )


class CustomerNote(BaseModel):
    id: str
    customer_id: str
    author_id: str | None = None
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(cls, customer_id: str, author_id: str | None, content: str) -> CustomerNote:
        return cls(
            id=str(uuid4()),
            customer_id=customer_id,
            author_id=author_id,
            content=content,
        )

    def to_orm(self) -> CustomerNoteORM:
        from halo.infrastructure.orm import CustomerNote as CustomerNoteORM

        return CustomerNoteORM(
            id=self.id,
            customer_id=self.customer_id,
            author_id=self.author_id,
            content=self.content,
        )


class CustomerAIInsights(BaseModel):
    id: str
    customer_id: str
    insights: dict
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(cls, customer_id: str, insights: dict) -> CustomerAIInsights:
        return cls(id=str(uuid4()), customer_id=customer_id, insights=insights)

    def to_orm(self) -> CustomerAIInsightsORM:
        from halo.infrastructure.orm import (
            CustomerAIInsights as CustomerAIInsightsORM,
        )

        return CustomerAIInsightsORM(
            id=self.id,
            customer_id=self.customer_id,
            insights=self.insights,
            generated_at=self.generated_at,
        )


class CustomerLink(BaseModel):
    id: str
    primary_customer_id: str
    linked_customer_id: str
    linked_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        primary_customer_id: str,
        linked_customer_id: str,
        linked_by: str | None = None,
    ) -> CustomerLink:
        return cls(
            id=str(uuid4()),
            primary_customer_id=primary_customer_id,
            linked_customer_id=linked_customer_id,
            linked_by=linked_by,
        )

    def to_orm(self) -> CustomerLinkORM:
        from halo.infrastructure.orm import CustomerLink as CustomerLinkORM

        return CustomerLinkORM(
            id=self.id,
            primary_customer_id=self.primary_customer_id,
            linked_customer_id=self.linked_customer_id,
            linked_by=self.linked_by,
        )
