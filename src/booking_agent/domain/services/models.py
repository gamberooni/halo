from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

if TYPE_CHECKING:
    from booking_agent.infrastructure.orm import Service as ServiceORM


class Service(BaseModel):
    id: str
    name: str
    description: str | None = None
    duration_minutes: int
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("duration_minutes")
    @classmethod
    def duration_must_be_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("duration_minutes must be greater than 0")
        return v

    @classmethod
    def new(
        cls,
        name: str,
        description: str | None = None,
        duration_minutes: int = 60,
    ) -> Service:
        return cls(
            id=str(uuid4()),
            name=name,
            description=description,
            duration_minutes=duration_minutes,
        )

    def to_orm(self) -> ServiceORM:
        from booking_agent.infrastructure.orm import Service as ServiceORM

        return ServiceORM(
            id=self.id,
            name=self.name,
            description=self.description,
            duration_minutes=self.duration_minutes,
            is_active=self.is_active,
        )
