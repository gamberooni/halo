from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

from halo.exceptions import BadRequestError

if TYPE_CHECKING:
    from halo.infrastructure.orm import Outlet as OutletORM


class Outlet(BaseModel):
    id: str
    name: str
    address: str | None = None
    phone: str | None = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def new(cls, name: str, address: str | None = None, phone: str | None = None) -> Outlet:
        if not name.strip():
            raise BadRequestError("Outlet name must be non-empty")
        return cls(id=str(uuid4()), name=name, address=address, phone=phone)

    def to_orm(self) -> OutletORM:
        from halo.infrastructure.orm import Outlet as OutletORM

        return OutletORM(
            id=self.id,
            name=self.name,
            address=self.address,
            phone=self.phone,
            is_active=self.is_active,
        )
