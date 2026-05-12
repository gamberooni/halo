from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from halo.domain.blasts.models import Blast


class BlastCreate(BaseModel):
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
    manual_customer_ids: list[str] | None = None
    draft: bool = False


class BlastUpdate(BaseModel):
    message_body: str | None = None
    template_name: str | None = None
    template_variables: dict | None = None
    media_url: str | None = None
    media_id: str | None = None
    buttons: list[dict] | None = None
    cards: list[dict] | None = None
    filter_criteria: dict | None = None
    manual_customer_ids: list[str] | None = None


class BlastOut(BaseModel):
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
    status: str
    recipient_count: int
    sent_count: int
    failed_count: int
    skipped_count: int
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime
    manual_customer_ids: list[str] | None = None

    @classmethod
    def from_domain(cls, blast: Blast, manual_customer_ids: list[str] | None = None) -> BlastOut:
        return cls(
            id=blast.id,
            platform=blast.platform,
            message_type=blast.message_type,
            message_body=blast.message_body,
            template_name=blast.template_name,
            template_variables=blast.template_variables,
            media_url=blast.media_url,
            media_id=blast.media_id,
            buttons=blast.buttons,
            cards=blast.cards,
            filter_criteria=blast.filter_criteria,
            status=blast.status,
            recipient_count=blast.recipient_count,
            sent_count=blast.sent_count,
            failed_count=blast.failed_count,
            skipped_count=blast.skipped_count,
            created_by=blast.created_by,
            created_at=blast.created_at,
            updated_at=blast.updated_at,
            manual_customer_ids=manual_customer_ids,
        )


class BlastRecipientOut(BaseModel):
    id: str
    blast_id: str
    customer_id: str | None = None
    platform_conversation_id: str | None = None
    source: str
    status: str
    error: str | None = None
    sent_at: datetime | None = None
    meta_message_id: str | None = None
    delivery_status: str | None = None
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    created_at: datetime

    @classmethod
    def from_domain(cls, recipient) -> BlastRecipientOut:
        return cls(
            id=recipient.id,
            blast_id=recipient.blast_id,
            customer_id=recipient.customer_id,
            platform_conversation_id=recipient.platform_conversation_id,
            source=recipient.source,
            status=recipient.status,
            error=recipient.error,
            sent_at=recipient.sent_at,
            meta_message_id=recipient.meta_message_id,
            delivery_status=recipient.delivery_status,
            delivered_at=recipient.delivered_at,
            read_at=recipient.read_at,
            created_at=recipient.created_at,
        )


class BlastDetailOut(BaseModel):
    blast: BlastOut
    recipients: list[BlastRecipientOut]
    analytics_summary: BlastAnalyticsSummary


class BlastAnalyticsSummary(BaseModel):
    sent_count: int
    delivered_count: int
    read_count: int
    failed_count: int
    skipped_count: int
    delivered_pct: float
    read_pct: float


class MediaUploadOut(BaseModel):
    media_url: str
    media_id: str | None = None
    content_type: str
