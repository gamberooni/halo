from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class BusinessClosure(BaseEntityMixin, Base):
    __tablename__ = "business_closures"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    outlet_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id", ondelete="CASCADE"), nullable=False
    )
    from_datetime: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    to_datetime: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    closure_type: Mapped[str] = mapped_column(sa.String, nullable=False)
    notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
