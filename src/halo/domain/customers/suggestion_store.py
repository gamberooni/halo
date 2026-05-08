from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, UTC

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.customers.suggestions import MergeSuggestion
from halo.infrastructure.orm import MergeSuggestion as MergeSuggestionORM


@dataclass
class MergeSuggestionDAO:
    session: AsyncSession

    async def add(
        self, customer_id: str, suspected_customer_id: str, source: str
    ) -> MergeSuggestion | None:
        """Insert a new suggestion, skipping if the pair already exists (in any direction)."""
        # Check both orderings
        result = await self.session.execute(
            select(MergeSuggestionORM).where(
                or_(
                    and_(
                        MergeSuggestionORM.customer_id == customer_id,
                        MergeSuggestionORM.suspected_customer_id == suspected_customer_id,
                    ),
                    and_(
                        MergeSuggestionORM.customer_id == suspected_customer_id,
                        MergeSuggestionORM.suspected_customer_id == customer_id,
                    ),
                )
            )
        )
        existing = result.scalar_one_or_none()
        if existing is not None:
            return None

        suggestion = MergeSuggestion.new(
            customer_id=customer_id,
            suspected_customer_id=suspected_customer_id,
            source=source,
        )
        orm = MergeSuggestionORM(
            id=suggestion.id,
            customer_id=suggestion.customer_id,
            suspected_customer_id=suggestion.suspected_customer_id,
            source=suggestion.source,
        )
        self.session.add(orm)
        await self.session.flush()
        return suggestion

    async def list_active(self) -> list[MergeSuggestion]:
        """Return all non-dismissed suggestions."""
        result = await self.session.execute(
            select(MergeSuggestionORM)
            .where(MergeSuggestionORM.dismissed_at.is_(None))
            .order_by(MergeSuggestionORM.created_at.desc())
        )
        return [_from_row(r) for r in result.scalars().all()]

    async def get_by_id(self, suggestion_id: str) -> MergeSuggestion | None:
        row = await self.session.get(MergeSuggestionORM, suggestion_id)
        return _from_row(row) if row else None

    async def dismiss(self, suggestion_id: str, permanently: bool) -> bool:
        row = await self.session.get(MergeSuggestionORM, suggestion_id)
        if row is None:
            return False
        row.dismissed_at = datetime.now(UTC)
        row.dismissed_permanently = permanently
        await self.session.commit()
        return True

    async def delete_for_pair(self, customer_id: str, suspected_customer_id: str) -> None:
        """Remove suggestion when the pair has been merged."""
        result = await self.session.execute(
            select(MergeSuggestionORM).where(
                or_(
                    and_(
                        MergeSuggestionORM.customer_id == customer_id,
                        MergeSuggestionORM.suspected_customer_id == suspected_customer_id,
                    ),
                    and_(
                        MergeSuggestionORM.customer_id == suspected_customer_id,
                        MergeSuggestionORM.suspected_customer_id == customer_id,
                    ),
                )
            )
        )
        row = result.scalar_one_or_none()
        if row is not None:
            await self.session.delete(row)
            await self.session.flush()

    async def reset_transient_dismissals(self) -> int:
        """At scan time: un-dismiss entries that were only skipped for one scan."""
        result = await self.session.execute(
            select(MergeSuggestionORM).where(
                and_(
                    MergeSuggestionORM.dismissed_at.is_not(None),
                    MergeSuggestionORM.dismissed_permanently.is_(False),
                )
            )
        )
        rows = result.scalars().all()
        for row in rows:
            row.dismissed_at = None
        if rows:
            await self.session.flush()
        return len(rows)


def _from_row(row: MergeSuggestionORM) -> MergeSuggestion:
    return MergeSuggestion(
        id=row.id,
        customer_id=row.customer_id,
        suspected_customer_id=row.suspected_customer_id,
        source=row.source,
        dismissed_at=row.dismissed_at,
        dismissed_permanently=row.dismissed_permanently,
        created_at=row.created_at,
    )
