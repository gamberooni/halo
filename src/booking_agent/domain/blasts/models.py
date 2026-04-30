from __future__ import annotations

from datetime import datetime, UTC
from enum import Enum
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import (
        Blast as BlastORM,
        BlastRecipient as BlastRecipientORM,
        BlastOptOut as BlastOptOutORM,
    )


class BlastStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    SENDING = "sending"
    COMPLETE = "complete"
    FAILED = "failed"


class RecipientStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"


class DeliveryStatus(str, Enum):
    PENDING = "pending"
    DELIVERED = "delivered"
    READ = "read"


class RecipientSource(str, Enum):
    FILTER = "filter"
    MANUAL = "manual"


class Blast(BaseModel):
    id: str
    platform: str
    message_type: str
    message_body: str | None = None
    template_name: str | None = None
    template_variables: dict | None = None
    media_url: str | None = None
    media_id: str | None = None
    buttons: list[dict] | None = None
    cards: list[dict] | None = None
    filter_criteria: dict | None = None
    status: BlastStatus = BlastStatus.DRAFT
    recipient_count: int = 0
    sent_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    created_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        platform: str,
        message_type: str,
        message_body: str | None = None,
        template_name: str | None = None,
        template_variables: dict | None = None,
        media_url: str | None = None,
        media_id: str | None = None,
        buttons: list[dict] | None = None,
        cards: list[dict] | None = None,
        filter_criteria: dict | None = None,
        status: BlastStatus = BlastStatus.DRAFT,
        recipient_count: int = 0,
        created_by: str | None = None,
    ) -> Blast:
        return cls(
            id=str(uuid4()),
            platform=platform,
            message_type=message_type,
            message_body=message_body,
            template_name=template_name,
            template_variables=template_variables,
            media_url=media_url,
            media_id=media_id,
            buttons=buttons,
            cards=cards,
            filter_criteria=filter_criteria,
            status=status,
            recipient_count=recipient_count,
            created_by=created_by,
        )

    def to_orm(self) -> BlastORM:
        from booking_agent.infrastructure.orm import Blast as BlastORM

        return BlastORM(
            id=self.id,
            platform=self.platform,
            message_type=self.message_type,
            message_body=self.message_body,
            template_name=self.template_name,
            template_variables=self.template_variables,
            media_url=self.media_url,
            media_id=self.media_id,
            buttons=self.buttons,
            cards=self.cards,
            filter_criteria=self.filter_criteria,
            status=self.status,
            recipient_count=self.recipient_count,
            sent_count=self.sent_count,
            failed_count=self.failed_count,
            skipped_count=self.skipped_count,
            created_by=self.created_by,
        )


class BlastRecipient(BaseModel):
    id: str
    blast_id: str
    customer_id: str | None = None
    platform_conversation_id: str | None = None
    source: RecipientSource = RecipientSource.FILTER
    status: RecipientStatus = RecipientStatus.PENDING
    error: str | None = None
    sent_at: datetime | None = None
    meta_message_id: str | None = None
    delivery_status: DeliveryStatus | None = None
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        blast_id: str,
        customer_id: str | None = None,
        platform_conversation_id: str | None = None,
        source: RecipientSource = RecipientSource.FILTER,
        status: RecipientStatus = RecipientStatus.PENDING,
        error: str | None = None,
    ) -> BlastRecipient:
        return cls(
            id=str(uuid4()),
            blast_id=blast_id,
            customer_id=customer_id,
            platform_conversation_id=platform_conversation_id,
            source=source,
            status=status,
            error=error,
        )

    def to_orm(self) -> BlastRecipientORM:
        from booking_agent.infrastructure.orm import BlastRecipient as BlastRecipientORM

        return BlastRecipientORM(
            id=self.id,
            blast_id=self.blast_id,
            customer_id=self.customer_id,
            platform_conversation_id=self.platform_conversation_id,
            source=self.source,
            status=self.status,
            error=self.error,
            sent_at=self.sent_at,
            meta_message_id=self.meta_message_id,
            delivery_status=self.delivery_status,
            delivered_at=self.delivered_at,
            read_at=self.read_at,
        )


class BlastOptOut(BaseModel):
    id: str
    customer_id: str
    platform: str
    opted_out_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(cls, customer_id: str, platform: str) -> BlastOptOut:
        return cls(
            id=str(uuid4()),
            customer_id=customer_id,
            platform=platform,
        )

    def to_orm(self) -> BlastOptOutORM:
        from booking_agent.infrastructure.orm import BlastOptOut as BlastOptOutORM

        return BlastOptOutORM(
            id=self.id,
            customer_id=self.customer_id,
            platform=self.platform,
        )
