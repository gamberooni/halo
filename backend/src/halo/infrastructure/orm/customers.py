from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class Customer(BaseEntityMixin, Base):
    __tablename__ = "customers"
    __table_args__ = (sa.Index("idx_customers_phone", "phone"),)

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    email: Mapped[str] = mapped_column(sa.String, nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
    preferred_channel: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    preferred_channel_manual: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.false()
    )
    whatsapp_id: Mapped[str | None] = mapped_column(sa.String, nullable=True, index=True)
    messenger_id: Mapped[str | None] = mapped_column(sa.String, nullable=True, index=True)
    instagram_id: Mapped[str | None] = mapped_column(sa.String, nullable=True, index=True)
