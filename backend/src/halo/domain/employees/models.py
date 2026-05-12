from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from halo.infrastructure.orm import Employee as EmployeeORM


class Employee(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None = None
    is_active: bool = True
    linked: bool = False
    outlet_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(cls, name: str, email: str, phone: str | None = None) -> Employee:
        return cls(id=str(uuid4()), name=name, email=email, phone=phone)

    def to_orm(self) -> EmployeeORM:
        from halo.infrastructure.orm import Employee as EmployeeORM

        return EmployeeORM(
            id=self.id,
            name=self.name,
            email=self.email,
            phone=self.phone,
            is_active=self.is_active,
        )
