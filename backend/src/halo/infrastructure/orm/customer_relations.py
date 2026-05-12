from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class CustomerNote(BaseEntityMixin, Base):
    __tablename__ = "customer_notes"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    author_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)


class CustomerAIInsights(BaseEntityMixin, Base):
    __tablename__ = "customer_ai_insights"
    __table_args__ = (
        sa.UniqueConstraint("customer_id", name="uq_customer_ai_insights_customer_id"),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    insights: Mapped[dict] = mapped_column(JSONB, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


class CustomerLink(Base):
    __tablename__ = "customer_links"
    __table_args__ = (
        sa.UniqueConstraint("linked_customer_id", name="uq_customer_links_linked"),
        sa.CheckConstraint(
            "primary_customer_id <> linked_customer_id",
            name="ck_customer_links_no_self_link",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    primary_customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id"), nullable=False
    )
    linked_customer_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("customers.id"), nullable=False
    )
    linked_by: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


class MergeSuggestion(Base):
    __tablename__ = "merge_suggestions"
    __table_args__ = (
        sa.UniqueConstraint(
            "customer_id", "suspected_customer_id", name="uq_merge_suggestions_pair"
        ),
        sa.CheckConstraint(
            "customer_id <> suspected_customer_id",
            name="ck_merge_suggestions_no_self",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        sa.String,
        sa.ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    suspected_customer_id: Mapped[str] = mapped_column(
        sa.String,
        sa.ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(sa.String, nullable=False)
    dismissed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    dismissed_permanently: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.false()
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )
