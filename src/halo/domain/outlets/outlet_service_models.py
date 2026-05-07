from __future__ import annotations

from pydantic import BaseModel


class OutletService(BaseModel):
    outlet_id: str
    service_id: str
    is_active: bool = True

    model_config = {"from_attributes": True}
