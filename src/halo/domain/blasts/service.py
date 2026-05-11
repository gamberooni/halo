from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.blasts.dao import BlastDAO, BlastRecipientDAO, OptOutDAO
from halo.domain.blasts.models import (
    Blast,
    BlastStatus,
    BlastRecipient,
    RecipientSource,
    RecipientStatus,
)
from halo.infrastructure.orm import (
    Conversation as ConversationORM,
    Appointment as AppointmentORM,
)


@dataclass
class BlastService:
    """Manages broadcast blast creation, draft-to-send workflow, and recipient opt-out filtering."""

    session: AsyncSession
    _blast_dao: BlastDAO = field(init=False)
    _recipient_dao: BlastRecipientDAO = field(init=False)
    _opt_out_dao: OptOutDAO = field(init=False)

    def __post_init__(self) -> None:
        self._blast_dao = BlastDAO(self.session)
        self._recipient_dao = BlastRecipientDAO(self.session)
        self._opt_out_dao = OptOutDAO(self.session)

    async def create_blast(
        self,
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
        manual_customer_ids: list[str] | None = None,
        draft: bool = False,
        created_by: str | None = None,
    ) -> Blast:
        manual_ids = set(manual_customer_ids or [])

        filter_customer_ids: set[str] = set()
        if filter_criteria:
            filter_customer_ids = await _resolve_filter_recipients(
                self.session, platform, filter_criteria
            )

        merged_ids = filter_customer_ids | manual_ids
        opt_outs: dict[str, bool] = {}
        resolved_recipients: list[BlastRecipient] = []

        for customer_id in merged_ids:
            opted_out = await self._opt_out_dao.get(customer_id, platform)
            if opted_out is not None:
                opt_outs[customer_id] = True
                resolved_recipients.append(
                    BlastRecipient.new(
                        blast_id="",
                        customer_id=customer_id,
                        source=(
                            RecipientSource.FILTER
                            if customer_id in filter_customer_ids
                            else RecipientSource.MANUAL
                        ),
                        status=RecipientStatus.SKIPPED,
                        error="opted_out",
                    )
                )
                continue

            conv_id = await _get_platform_conversation_id(self.session, customer_id, platform)
            resolved_recipients.append(
                BlastRecipient.new(
                    blast_id="",
                    customer_id=customer_id,
                    platform_conversation_id=conv_id,
                    source=(
                        RecipientSource.FILTER
                        if customer_id in filter_customer_ids
                        else RecipientSource.MANUAL
                    ),
                )
            )

        skipped_count = sum(1 for r in resolved_recipients if r.status == RecipientStatus.SKIPPED)
        recipient_count = len(resolved_recipients)
        status = BlastStatus.DRAFT if draft else BlastStatus.PENDING

        blast = Blast.new(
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
        blast.skipped_count = skipped_count

        blast = await self._blast_dao.create(blast)

        for recipient in resolved_recipients:
            recipient.blast_id = blast.id

        if resolved_recipients:
            await self._recipient_dao.bulk_create(resolved_recipients)

        return blast

    async def update_draft(self, blast_id: str, **fields) -> Blast:
        blast = await self._blast_dao.get_by_id(blast_id)
        if blast is None:
            raise ValueError(f"Blast {blast_id} not found")
        if blast.status != BlastStatus.DRAFT:
            raise ValueError(f"Blast {blast_id} is not a draft (status={blast.status})")

        updated = await self._blast_dao.update_blast(blast_id, **fields)
        if updated is None:
            raise ValueError(f"Blast {blast_id} not found")
        return updated

    async def send_draft(self, blast_id: str) -> Blast:
        blast = await self._blast_dao.get_by_id(blast_id)
        if blast is None:
            raise ValueError(f"Blast {blast_id} not found")
        if blast.status != BlastStatus.DRAFT:
            raise ValueError(f"Blast {blast_id} is not a draft (status={blast.status})")

        updated = await self._blast_dao.update_status(blast_id, BlastStatus.PENDING)
        if updated is None:
            raise ValueError(f"Blast {blast_id} not found")
        return updated


async def _resolve_filter_recipients(
    session: AsyncSession,
    platform: str,
    filter_criteria: dict,
) -> set[str]:
    stmt = select(distinct(ConversationORM.customer_id)).where(ConversationORM.platform == platform)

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
            from datetime import datetime

            stmt = stmt.where(AppointmentORM.start_time >= datetime.fromisoformat(booked_after))
        if booked_before:
            from datetime import datetime

            stmt = stmt.where(AppointmentORM.start_time <= datetime.fromisoformat(booked_before))

    result = await session.execute(stmt)
    rows = result.scalars().all()
    return set(rows)


async def _get_platform_conversation_id(
    session: AsyncSession,
    customer_id: str,
    platform: str,
) -> str | None:
    stmt = (
        select(ConversationORM.platform_conversation_id)
        .where(ConversationORM.customer_id == customer_id)
        .where(ConversationORM.platform == platform)
        .limit(1)
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    return row
