from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column


class BaseEntityMixin:
    """Mixin that adds created_at and updated_at columns to ORM models.

    Both timestamps are set by the database server automatically:
    - created_at: set once on INSERT via server default (now())
    - updated_at: set on INSERT and refreshed on every UPDATE
      via server default + server_onupdate
    """

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
        server_onupdate=sa.FetchedValue(),
    )
