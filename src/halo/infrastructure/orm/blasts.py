from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class Blast(BaseEntityMixin, Base):
    __tablename__ = "blasts"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    platform: Mapped[str] = mapped_column(sa.String, nullable=False)
    message_type: Mapped[str] = mapped_column(sa.String, nullable=False)
    message_body: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    template_name: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    template_variables: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    media_url: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    media_id: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    buttons: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    cards: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    filter_criteria: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="draft")
    recipient_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    sent_count: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default=sa.text("0"))
    failed_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    skipped_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    created_by: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class BlastRecipient(Base):
    __tablename__ = "blast_recipients"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    blast_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("blasts.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("customers.id", ondelete="SET NULL"), nullable=True
    )
    platform_conversation_id: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    source: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="filter")
    status: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="pending")
    error: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    meta_message_id: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    delivery_status: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


class BlastOptOut(Base):
    __tablename__ = "blast_opt_outs"
    __table_args__ = (
        sa.UniqueConstraint("customer_id", "platform", name="uq_blast_opt_outs_customer_platform"),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(sa.String, nullable=False)
    opted_out_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )
