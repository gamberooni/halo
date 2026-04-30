"""drop prompt_templates message_templates and conversations test_prompt_id

Revision ID: 78e577cd3c9b
Revises: 1feab924aaa6
Create Date: 2026-04-30

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "78e577cd3c9b"
down_revision = "1feab924aaa6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop FK constraint and column on conversations first (references prompt_templates)
    op.drop_constraint(
        "conversations_test_prompt_id_fkey",
        "conversations",
        type_="foreignkey",
    )
    op.drop_column("conversations", "test_prompt_id")

    # Drop the two tables
    op.drop_table("message_templates")
    op.drop_table("prompt_templates")


def downgrade() -> None:
    op.create_table(
        "prompt_templates",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("created_by", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "version", name="uq_prompt_templates_name_version"),
    )

    op.create_table(
        "message_templates",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False, unique=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.add_column(
        "conversations",
        sa.Column("test_prompt_id", sa.String(), nullable=True),
    )
    op.create_foreign_key(
        "conversations_test_prompt_id_fkey",
        "conversations",
        "prompt_templates",
        ["test_prompt_id"],
        ["id"],
        ondelete="SET NULL",
    )
