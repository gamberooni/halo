from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

from booking_agent.domain.chat.models import Platform

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import Customer as CustomerORM
    from booking_agent.infrastructure.orm import CustomerNote as CustomerNoteORM
    from booking_agent.infrastructure.orm import (
        CustomerAIInsights as CustomerAIInsightsORM,
    )


class Customer(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None = None
    notes: str | None = None
    is_active: bool = True
    preferred_channel: Platform | None = None
    preferred_channel_manual: bool = False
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
    ) -> Customer:
        return cls(
            id=str(uuid4()),
            name=name,
            email=email,
            phone=phone,
            notes=notes,
            preferred_channel=preferred_channel,
            preferred_channel_manual=preferred_channel_manual,
        )

    def to_orm(self) -> CustomerORM:
        from booking_agent.infrastructure.orm import Customer as CustomerORM

        return CustomerORM(
            id=self.id,
            name=self.name,
            email=self.email,
            phone=self.phone,
            notes=self.notes,
            is_active=self.is_active,
            preferred_channel=self.preferred_channel,
            preferred_channel_manual=self.preferred_channel_manual,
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
        from booking_agent.infrastructure.orm import CustomerNote as CustomerNoteORM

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
        from booking_agent.infrastructure.orm import (
            CustomerAIInsights as CustomerAIInsightsORM,
        )

        return CustomerAIInsightsORM(
            id=self.id,
            customer_id=self.customer_id,
            insights=self.insights,
            generated_at=self.generated_at,
        )
