from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from halo.infrastructure.mixin import BaseEntityMixin
from halo.infrastructure.orm.base import Base


class MetaTemplateConfig(BaseEntityMixin, Base):
    __tablename__ = "meta_template_configs"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    event_type: Mapped[str] = mapped_column(sa.String, nullable=False, unique=True)
    template_name: Mapped[str] = mapped_column(sa.String, nullable=False)
    language_code: Mapped[str] = mapped_column(sa.String, nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
    updated_by: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class ReplySnippet(BaseEntityMixin, Base):
    __tablename__ = "reply_snippets"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    title: Mapped[str] = mapped_column(sa.String, nullable=False)
    category: Mapped[str] = mapped_column(sa.String, nullable=False)
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)
    locale: Mapped[str] = mapped_column(sa.String, nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
    created_by: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
