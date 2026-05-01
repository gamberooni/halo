from __future__ import annotations

from datetime import date, datetime, UTC
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import BusinessClosure as BusinessClosureORM


class ClosureType(StrEnum):
    PUBLIC_HOLIDAY = "public_holiday"
    PLANNED_CLOSURE = "planned_closure"


class BusinessClosure(BaseModel):
    id: str
    outlet_id: str
    from_date: date
    to_date: date
    name: str
    closure_type: ClosureType
    notes: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(
        cls,
        outlet_id: str,
        from_date: date,
        to_date: date,
        name: str,
        closure_type: ClosureType,
        notes: str | None = None,
    ) -> BusinessClosure:
        return cls(
            id=str(uuid4()),
            outlet_id=outlet_id,
            from_date=from_date,
            to_date=to_date,
            name=name,
            closure_type=closure_type,
            notes=notes,
        )

    def to_orm(self) -> BusinessClosureORM:
        from booking_agent.infrastructure.orm import BusinessClosure as BusinessClosureORM

        return BusinessClosureORM(
            id=self.id,
            outlet_id=self.outlet_id,
            from_date=self.from_date,
            to_date=self.to_date,
            name=self.name,
            closure_type=self.closure_type.value,
            notes=self.notes,
        )
