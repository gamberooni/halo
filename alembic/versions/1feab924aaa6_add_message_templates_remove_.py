"""add_message_templates_remove_summarisation

Revision ID: 1feab924aaa6
Revises: 4dcb0bfb5b5e
Create Date: 2026-04-30 00:38:43.642476

"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision: str = "1feab924aaa6"
down_revision: str | Sequence[str] | None = "4dcb0bfb5b5e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_MESSAGE_SEED_DATA = [
    {
        "id": str(uuid4()),
        "name": "welcome",
        "content": "Hi! Welcome to {shop_name}. How can I help you today?",
    },
    {
        "id": str(uuid4()),
        "name": "idle_warning",
        "content": (
            "This session will close in {minutes} minute(s) due to inactivity. "
            "Send a message to keep it open."
        ),
    },
    {
        "id": str(uuid4()),
        "name": "idle_timeout",
        "content": (
            "This session has been closed due to inactivity. "
            "Feel free to start a new conversation anytime."
        ),
    },
    {
        "id": str(uuid4()),
        "name": "post_booking",
        "content": (
            "Your {title} with {employee} is confirmed for "
            "{date} at {time}. We look forward to seeing you!"
        ),
    },
]


def upgrade() -> None:
    op.create_table(
        "message_templates",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    message_templates = sa.table(
        "message_templates",
        sa.column("id", sa.String),
        sa.column("name", sa.String),
        sa.column("content", sa.Text),
    )
    op.bulk_insert(message_templates, _MESSAGE_SEED_DATA)

    op.execute("DELETE FROM prompt_templates WHERE name = 'summarisation'")


def downgrade() -> None:
    op.drop_table("message_templates")
