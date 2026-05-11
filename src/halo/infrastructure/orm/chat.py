from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class Conversation(BaseEntityMixin, Base):
    __tablename__ = "conversations"
    __table_args__ = (
        sa.UniqueConstraint(
            "platform",
            "platform_conversation_id",
            name="uq_conversations_platform_external_id",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id"), nullable=False
    )
    platform: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="web")
    platform_conversation_id: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    status: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="active")
    handover_summary: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    outlet_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id", ondelete="SET NULL"), nullable=True
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("conversations.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(sa.String, nullable=False)
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )
