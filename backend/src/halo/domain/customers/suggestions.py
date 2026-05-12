from __future__ import annotations

from datetime import datetime, UTC
from uuid import uuid4

from pydantic import BaseModel, Field


class MergeSuggestion(BaseModel):
    """A system-generated suggestion that two customer records may belong to the same person."""

    id: str
    customer_id: str
    suspected_customer_id: str
    source: str
    dismissed_at: datetime | None = None
    dismissed_permanently: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(cls, customer_id: str, suspected_customer_id: str, source: str) -> MergeSuggestion:
        return cls(
            id=str(uuid4()),
            customer_id=customer_id,
            suspected_customer_id=suspected_customer_id,
            source=source,
        )
