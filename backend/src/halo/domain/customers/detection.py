from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.customers.suggestion_store import MergeSuggestionDAO
from halo.infrastructure.orm import Customer as CustomerORM
from halo.infrastructure.orm import CustomerLink as CustomerLinkORM


def _normalise_name(name: str) -> str:
    """Lowercase, strip accents, sort tokens — 'Tan Wei Ling' == 'Wei Ling Tan'."""
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_only = nfkd.encode("ascii", "ignore").decode("ascii")
    tokens = sorted(ascii_only.lower().split())
    return " ".join(tokens)


@dataclass
class DuplicateDetectionService:
    session: AsyncSession

    async def run(self) -> int:
        """Scan all active customers for duplicates. Returns number of new suggestions added."""
        dao = MergeSuggestionDAO(self.session)

        # Clear "skip this scan" dismissals so they re-appear
        await dao.reset_transient_dismissals()

        # Collect all existing linked customer IDs so we can skip already-resolved pairs
        linked_result = await self.session.execute(select(CustomerLinkORM.linked_customer_id))
        linked_ids: set[str] = {r[0] for r in linked_result.all()}

        added = 0

        # Pass 1 — shared phone number
        added += await self._detect_by_column(dao, CustomerORM.phone, "same-phone", linked_ids)

        # Pass 2 — shared platform IDs
        src = "same-platform-id"
        added += await self._detect_by_column(dao, CustomerORM.whatsapp_id, src, linked_ids)
        added += await self._detect_by_column(dao, CustomerORM.messenger_id, src, linked_ids)
        added += await self._detect_by_column(dao, CustomerORM.instagram_id, src, linked_ids)

        # Pass 3 — token-sorted name match (only for customers not already caught above)
        added += await self._detect_by_name(dao, linked_ids)

        await self.session.commit()
        return added

    async def _detect_by_column(
        self,
        dao: MergeSuggestionDAO,
        column,
        source: str,
        linked_ids: set[str],
    ) -> int:
        """Group active customers by a column value; flag groups of 2+ as duplicates."""
        result = await self.session.execute(
            select(column, func.array_agg(CustomerORM.id).label("ids"))
            .where(
                CustomerORM.is_active.is_(True),
                column.is_not(None),
            )
            .group_by(column)
            .having(func.count() > 1)
        )

        added = 0
        for row in result.all():
            ids: list[str] = row[1]
            # Emit one suggestion per unique unordered pair in the group
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    a, b = ids[i], ids[j]
                    # Skip if either is a linked alias (already resolved)
                    if a in linked_ids or b in linked_ids:
                        continue
                    suggestion = await dao.add(a, b, source)
                    if suggestion is not None:
                        added += 1
        return added

    async def _detect_by_name(self, dao: MergeSuggestionDAO, linked_ids: set[str]) -> int:
        """Detect customers whose names are the same after token-sorting and normalisation."""
        result = await self.session.execute(
            select(CustomerORM.id, CustomerORM.name).where(CustomerORM.is_active.is_(True))
        )
        rows = result.all()

        # Build normalised name → list of customer IDs
        buckets: dict[str, list[str]] = {}
        for cid, name in rows:
            if not name:
                continue
            key = _normalise_name(name)
            buckets.setdefault(key, []).append(cid)

        added = 0
        for ids in buckets.values():
            if len(ids) < 2:
                continue
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    a, b = ids[i], ids[j]
                    if a in linked_ids or b in linked_ids:
                        continue
                    suggestion = await dao.add(a, b, "same-name")
                    if suggestion is not None:
                        added += 1
        return added
