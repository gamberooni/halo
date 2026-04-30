from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from booking_agent.domain.outlets.models import Outlet


class OutletCreate(BaseModel):
    name: str
    address: str | None = None


class OutletUpdate(BaseModel):
    name: str | None = None
    address: str | None = None
    is_active: bool | None = None


class OutletOut(BaseModel):
    id: str
    name: str
    address: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, outlet: Outlet) -> OutletOut:
        return cls(
            id=outlet.id,
            name=outlet.name,
            address=outlet.address,
            is_active=outlet.is_active,
            created_at=outlet.created_at,
            updated_at=outlet.updated_at,
        )
