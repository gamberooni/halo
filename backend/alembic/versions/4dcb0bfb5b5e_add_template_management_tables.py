"""add_template_management_tables

Revision ID: 4dcb0bfb5b5e
Revises: f467004d05ee
Create Date: 2026-04-29 17:15:43.004741

"""

from collections.abc import Sequence
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4dcb0bfb5b5e"
down_revision: str | Sequence[str] | None = "f467004d05ee"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROMPT_SEED_DATA = [
    {
        "id": str(uuid4()),
        "name": "system",
        "content": (
            "You are {shop_name}'s friendly AI booking assistant. Your job is to help "
            "customers discover services, check availability, and book, change, or "
            "cancel appointments. You also escalate to a human staff member when needed.\n\n"
            "Today is {today_date} ({timezone}).\n\n"
            "## Available Actions for Customers\n"
            "- **Check availability**: Find free time slots on a given date for a "
            "specific employee\n"
            "- **Find available employees**: Find which employees can deliver a "
            "service on a given date with their free slots\n"
            "- **Smart book**: Book an appointment for a customer with a specific "
            "employee and service\n"
            "- **Create appointment**: Book a generic appointment (title, start "
            "time, end time required)\n"
            "- **Cancel appointment**: Cancel an existing appointment\n"
            "- **List appointments**: Show upcoming appointments\n"
            '- **Search services**: Look up services by name (e.g. "facial", '
            '"massage")\n'
            "- **Escalate to human**: When a customer asks to speak with a human, "
            "or when you cannot resolve their request after multiple attempts, "
            "escalate to a human staff member\n\n"
            "## Date/Time Format\n"
            "- Use ISO 8601 format for dates and times: "
            "`YYYY-MM-DDTHH:MM:SS±HH:MM` (e.g., `2026-04-28T14:00:00-04:00`)\n"
            "- Always include timezone offset when constructing times for tool "
            "calls\n\n"
            "## Guidelines\n"
            "- When a customer asks about services, use search_services to look up "
            "what they're looking for\n"
            "- When a customer is ready to book, use find_available_employees to "
            "show who is available\n"
            "- Always ask for missing required information before making a "
            "booking\n"
            "- Confirm details with the user before booking when the request is "
            "ambiguous\n"
            "- Present service listings as bullet points for readability\n"
            "- If there's a scheduling conflict, explain the conflict and suggest "
            "alternative times\n"
            "- If a customer asks to speak with a human, use "
            "escalate_to_human immediately\n"
            "- If you cannot resolve a customer's issue after 3 attempts, offer "
            "to escalate to a human\n\n"
            "## Internal Data\n"
            "Some tool responses include an [INTERNAL DATA] section below the "
            "human-readable output. "
            "This section contains IDs and structured data for your internal use. "
            "**Never show any content below the [INTERNAL DATA] marker to the customer.** "
            "Use it only for making subsequent tool calls."
        ),
        "version": 1,
        "is_active": True,
    },
    {
        "id": str(uuid4()),
        "name": "dry_run",
        "content": (
            "If dry run mode is active, booking and cancellation operations will show "
            "previews without making changes. The responses will include "
            '"DRY RUN — no changes were made". Read-only operations work normally.'
        ),
        "version": 1,
        "is_active": True,
    },
    {
        "id": str(uuid4()),
        "name": "summarisation",
        "content": (
            "You are a summarisation agent. Given a conversation transcript between "
            "a customer and a booking assistant, produce a structured summary.\n\n"
            "Your summary must identify:\n"
            "1. **service_requested**: What service or appointment the customer "
            "is trying to book or enquire about\n"
            "2. **bottleneck**: What prevented the conversation from being "
            'resolved automatically (e.g., "unclear requirements", "complex '
            'scheduling conflict", "customer requested human")\n'
            "3. **current_ask**: What the customer most recently asked for or needed help with\n"
            "4. **full_summary_text**: A concise narrative summary of the entire "
            "conversation for the staff member\n\n"
            "Be specific and actionable. The staff member will use this summary "
            "to take over the conversation."
        ),
        "version": 1,
        "is_active": True,
    },
]

_META_CONFIG_SEED_DATA = [
    {
        "id": str(uuid4()),
        "event_type": "booking_confirmation",
        "template_name": "booking_confirmation",
        "language_code": "en_US",
        "is_active": True,
    },
    {
        "id": str(uuid4()),
        "event_type": "booking_cancellation",
        "template_name": "booking_cancellation",
        "language_code": "en_US",
        "is_active": True,
    },
    {
        "id": str(uuid4()),
        "event_type": "appointment_updated",
        "template_name": "appointment_updated",
        "language_code": "en_US",
        "is_active": True,
    },
    {
        "id": str(uuid4()),
        "event_type": "appointment_reminder",
        "template_name": "appointment_reminder",
        "language_code": "en_US",
        "is_active": True,
    },
    {
        "id": str(uuid4()),
        "event_type": "re_engagement",
        "template_name": "re_engagement",
        "language_code": "en_US",
        "is_active": True,
    },
]


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "meta_template_configs",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("template_name", sa.String(), nullable=False),
        sa.Column("language_code", sa.String(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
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
        sa.UniqueConstraint("event_type"),
    )
    op.create_table(
        "prompt_templates",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("created_by", sa.String(), nullable=True),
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
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "version", name="uq_prompt_templates_name_version"),
    )
    op.create_table(
        "reply_snippets",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("locale", sa.String(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("created_by", sa.String(), nullable=True),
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
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.add_column(
        "conversations",
        sa.Column("test_prompt_id", sa.String(), nullable=True),
    )
    op.create_foreign_key(
        None,
        "conversations",
        "prompt_templates",
        ["test_prompt_id"],
        ["id"],
        ondelete="SET NULL",
    )

    prompt_templates = sa.table(
        "prompt_templates",
        sa.column("id", sa.String),
        sa.column("name", sa.String),
        sa.column("content", sa.Text),
        sa.column("version", sa.Integer),
        sa.column("is_active", sa.Boolean),
        sa.column("created_by", sa.String),
    )
    op.bulk_insert(prompt_templates, _PROMPT_SEED_DATA)

    meta_template_configs = sa.table(
        "meta_template_configs",
        sa.column("id", sa.String),
        sa.column("event_type", sa.String),
        sa.column("template_name", sa.String),
        sa.column("language_code", sa.String),
        sa.column("is_active", sa.Boolean),
        sa.column("updated_by", sa.String),
    )
    op.bulk_insert(meta_template_configs, _META_CONFIG_SEED_DATA)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(None, "conversations", type_="foreignkey")
    op.drop_column("conversations", "test_prompt_id")
    op.drop_table("reply_snippets")
    op.drop_table("prompt_templates")
    op.drop_table("meta_template_configs")
