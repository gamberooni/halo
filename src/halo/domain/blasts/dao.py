from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.blasts.models import (
    Blast,
    BlastOptOut,
    BlastRecipient,
    BlastStatus,
    DeliveryStatus,
    RecipientSource,
    RecipientStatus,
)
from halo.infrastructure.orm import (
    Blast as BlastORM,
    BlastOptOut as BlastOptOutORM,
    BlastRecipient as BlastRecipientORM,
)

_DEFAULT_PAGE_SIZE = 50


def _from_blast_row(row: BlastORM) -> Blast:
    return Blast(
        id=row.id,
        platform=row.platform,
        message_type=row.message_type,
        message_body=row.message_body,
        template_name=row.template_name,
        template_variables=row.template_variables,
        media_url=row.media_url,
        media_id=row.media_id,
        buttons=row.buttons,
        cards=row.cards,
        filter_criteria=row.filter_criteria,
        status=BlastStatus(row.status),
        recipient_count=row.recipient_count,
        sent_count=row.sent_count,
        failed_count=row.failed_count,
        skipped_count=row.skipped_count,
        created_by=row.created_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _from_recipient_row(row: BlastRecipientORM) -> BlastRecipient:
    return BlastRecipient(
        id=row.id,
        blast_id=row.blast_id,
        customer_id=row.customer_id,
        platform_conversation_id=row.platform_conversation_id,
        source=RecipientSource(row.source) if row.source else RecipientSource.FILTER,
        status=RecipientStatus(row.status) if row.status else RecipientStatus.PENDING,
        error=row.error,
        sent_at=row.sent_at,
        meta_message_id=row.meta_message_id,
        delivery_status=DeliveryStatus(row.delivery_status) if row.delivery_status else None,
        delivered_at=row.delivered_at,
        read_at=row.read_at,
        created_at=row.created_at,
    )


def _from_opt_out_row(row: BlastOptOutORM) -> BlastOptOut:
    return BlastOptOut(
        id=row.id,
        customer_id=row.customer_id,
        platform=row.platform,
        opted_out_at=row.opted_out_at,
        created_at=row.created_at,
    )


@dataclass
class BlastDAO:
    """CRUD operations for broadcast blast records."""

    session: AsyncSession

    async def create(self, blast: Blast) -> Blast:
        self.session.add(blast.to_orm())
        await self.session.commit()
        return blast

    async def get_by_id(self, blast_id: str) -> Blast | None:
        row = await self.session.get(BlastORM, blast_id)
        return _from_blast_row(row) if row else None

    async def list_all(
        self, limit: int = _DEFAULT_PAGE_SIZE, status_filter: str | None = None
    ) -> list[Blast]:
        stmt = select(BlastORM).order_by(BlastORM.created_at.desc())
        if status_filter is not None:
            stmt = stmt.where(BlastORM.status == status_filter)
        stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_from_blast_row(r) for r in rows]

    async def update_counts(
        self,
        blast_id: str,
        sent_count: int | None = None,
        failed_count: int | None = None,
        skipped_count: int | None = None,
        status: str | None = None,
    ) -> Blast | None:
        row = await self.session.get(BlastORM, blast_id)
        if row is None:
            return None
        if sent_count is not None:
            row.sent_count = sent_count
        if failed_count is not None:
            row.failed_count = failed_count
        if skipped_count is not None:
            row.skipped_count = skipped_count
        if status is not None:
            row.status = status
        await self.session.commit()
        return _from_blast_row(row)

    async def update_blast(self, blast_id: str, **fields) -> Blast | None:
        row = await self.session.get(BlastORM, blast_id)
        if row is None:
            return None
        for key, value in fields.items():
            if hasattr(row, key):
                setattr(row, key, value)
        await self.session.commit()
        return _from_blast_row(row)

    async def update_status(self, blast_id: str, status: str) -> Blast | None:
        row = await self.session.get(BlastORM, blast_id)
        if row is None:
            return None
        row.status = status
        await self.session.commit()
        return _from_blast_row(row)


@dataclass
class BlastRecipientDAO:
    """CRUD operations for blast recipient records and delivery tracking."""

    session: AsyncSession

    async def bulk_create(self, recipients: list[BlastRecipient]) -> list[BlastRecipient]:
        orm_rows = [r.to_orm() for r in recipients]
        self.session.add_all(orm_rows)
        await self.session.commit()
        return recipients

    async def list_by_blast(self, blast_id: str) -> list[BlastRecipient]:
        stmt = (
            select(BlastRecipientORM)
            .where(BlastRecipientORM.blast_id == blast_id)
            .order_by(BlastRecipientORM.created_at)
        )
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_from_recipient_row(r) for r in rows]

    async def update_status(
        self,
        recipient_id: str,
        status: str,
        error: str | None = None,
        sent_at: datetime | None = None,
    ) -> BlastRecipient | None:
        row = await self.session.get(BlastRecipientORM, recipient_id)
        if row is None:
            return None
        row.status = status
        if error is not None:
            row.error = error
        if sent_at is not None:
            row.sent_at = sent_at
        await self.session.commit()
        return _from_recipient_row(row)

    async def update_delivery(
        self,
        recipient_id: str,
        delivery_status: str,
        delivered_at: datetime | None = None,
        read_at: datetime | None = None,
    ) -> BlastRecipient | None:
        row = await self.session.get(BlastRecipientORM, recipient_id)
        if row is None:
            return None
        row.delivery_status = delivery_status
        if delivered_at is not None:
            row.delivered_at = delivered_at
        if read_at is not None:
            row.read_at = read_at
        await self.session.commit()
        return _from_recipient_row(row)

    async def get_by_meta_message_id(self, meta_message_id: str) -> BlastRecipient | None:
        stmt = select(BlastRecipientORM).where(BlastRecipientORM.meta_message_id == meta_message_id)
        result = await self.session.execute(stmt)
        row = result.scalar_one_or_none()
        return _from_recipient_row(row) if row else None


@dataclass
class OptOutDAO:
    """CRUD operations for blast opt-out records."""

    session: AsyncSession

    async def create(self, opt_out: BlastOptOut) -> BlastOptOut:
        self.session.add(opt_out.to_orm())
        await self.session.commit()
        return opt_out

    async def get(self, customer_id: str, platform: str) -> BlastOptOut | None:
        stmt = select(BlastOptOutORM).where(
            BlastOptOutORM.customer_id == customer_id,
            BlastOptOutORM.platform == platform,
        )
        result = await self.session.execute(stmt)
        row = result.scalar_one_or_none()
        return _from_opt_out_row(row) if row else None

    async def list_by_customer(self, customer_id: str) -> list[BlastOptOut]:
        stmt = select(BlastOptOutORM).where(BlastOptOutORM.customer_id == customer_id)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [_from_opt_out_row(r) for r in rows]

    async def delete(self, customer_id: str, platform: str) -> bool:
        stmt = (
            delete(BlastOptOutORM)
            .where(BlastOptOutORM.customer_id == customer_id)
            .where(BlastOptOutORM.platform == platform)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0
