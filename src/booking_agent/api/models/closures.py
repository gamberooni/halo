from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, model_validator

from booking_agent.domain.closures.models import BusinessClosure, ClosureType


class ClosureCreate(BaseModel):
    from_datetime: datetime
    to_datetime: datetime
    name: str
    closure_type: str
    notes: str | None = None

    @model_validator(mode="after")
    def validate_closure_type(self) -> ClosureCreate:
        if self.closure_type not in ClosureType.__members__.values():
            raise ValueError(
                f"closure_type must be one of: {', '.join(v.value for v in ClosureType)}"
            )
        return self

    @model_validator(mode="after")
    def validate_date_range(self) -> ClosureCreate:
        if self.to_datetime <= self.from_datetime:
            raise ValueError("to_datetime must be after from_datetime")
        return self


class ClosureOut(BaseModel):
    id: str
    outlet_id: str
    from_datetime: datetime
    to_datetime: datetime
    name: str
    closure_type: str
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, closure: BusinessClosure) -> ClosureOut:
        return cls(
            id=closure.id,
            outlet_id=closure.outlet_id,
            from_datetime=closure.from_datetime,
            to_datetime=closure.to_datetime,
            name=closure.name,
            closure_type=closure.closure_type.value,
            notes=closure.notes,
            created_at=closure.created_at,
            updated_at=closure.updated_at,
        )
