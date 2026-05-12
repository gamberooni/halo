from __future__ import annotations

from pydantic import BaseModel


class OutletServiceOut(BaseModel):
    id: str
    name: str
    description: str | None
    duration_minutes: int
    outlet_is_active: bool = True
