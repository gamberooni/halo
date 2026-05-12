from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from halo.domain.outlets.models import Outlet


class OutletCreate(BaseModel):
    name: str
    address: str | None = None
    phone: str | None = None


class OutletUpdate(BaseModel):
    name: str | None = None
    address: str | None = None
    phone: str | None = None
    is_active: bool | None = None


class OutletOut(BaseModel):
    id: str
    name: str
    address: str | None
    phone: str | None
    is_active: bool
    outlet_admin_email: str | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, outlet: Outlet, outlet_admin_email: str | None = None) -> OutletOut:
        return cls(
            id=outlet.id,
            name=outlet.name,
            address=outlet.address,
            phone=outlet.phone,
            is_active=outlet.is_active,
            outlet_admin_email=outlet_admin_email,
            created_at=outlet.created_at,
            updated_at=outlet.updated_at,
        )
