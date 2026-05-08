from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime

from halo.infrastructure.mixin import BaseEntityMixin


class Base(DeclarativeBase):
    pass


class Appointment(BaseEntityMixin, Base):
    __tablename__ = "appointments"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    title: Mapped[str] = mapped_column(sa.String, nullable=False)
    description: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    start_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="confirmed")
    employee_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("employees.id"), nullable=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("customers.id"), nullable=True
    )
    service_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="SET NULL"), nullable=True
    )
    reminder_sent: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.false()
    )
    outlet_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id"), nullable=True
    )


class AvailabilityRule(BaseEntityMixin, Base):
    __tablename__ = "availability_rules"
    __table_args__ = (
        sa.UniqueConstraint(
            "employee_id",
            "day_of_week",
            "start_time",
            "end_time",
            name="uq_availability_rules_employee_day_slot",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    day_of_week: Mapped[int] = mapped_column(
        sa.Integer,
        sa.CheckConstraint("day_of_week >= 0 AND day_of_week <= 6"),
        nullable=False,
    )
    start_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    end_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    employee_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("employees.id"), nullable=True
    )


class Employee(BaseEntityMixin, Base):
    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    email: Mapped[str] = mapped_column(sa.String, nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
    user_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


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


class Service(BaseEntityMixin, Base):
    __tablename__ = "services"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    description: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(
        sa.Integer,
        sa.CheckConstraint("duration_minutes > 0"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())


class EmployeeService(Base):
    """Junction table — no timestamps needed."""

    __tablename__ = "employee_services"

    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )


class AvailabilityRuleService(Base):
    """Junction table — no timestamps needed."""

    __tablename__ = "availability_rule_services"

    rule_id: Mapped[str] = mapped_column(
        sa.String,
        sa.ForeignKey("availability_rules.id", ondelete="CASCADE"),
        primary_key=True,
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )


class TokenBlacklist(Base):
    __tablename__ = "token_blacklist"

    jti: Mapped[str] = mapped_column(sa.String, primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, index=True
    )


class User(BaseEntityMixin, Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    email: Mapped[str] = mapped_column(sa.String, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(sa.String, nullable=False)
    role: Mapped[str] = mapped_column(sa.String, nullable=False, server_default="staff")
    employee_id: Mapped[str | None] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())
    must_change_password: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.false()
    )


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
    """Messages are immutable — no updated_at, no BaseEntityMixin."""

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


class Outlet(BaseEntityMixin, Base):
    __tablename__ = "outlets"
    __table_args__ = (sa.UniqueConstraint("name", name="uq_outlets_name"),)

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String, nullable=False)
    address: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    phone: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())


class EmployeeOutlet(Base):
    """Junction table — no timestamps needed."""

    __tablename__ = "employee_outlets"

    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True
    )
    outlet_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id", ondelete="CASCADE"), primary_key=True
    )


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


class OutletService(Base):
    __tablename__ = "outlet_services"

    outlet_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("outlets.id", ondelete="CASCADE"), primary_key=True
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.true())


class EmployeeLeave(BaseEntityMixin, Base):
    __tablename__ = "employee_leaves"
    __table_args__ = (
        sa.CheckConstraint(
            "to_date >= from_date",
            name="ck_employee_leaves_to_date_gte_from_date",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    from_date: Mapped[datetime] = mapped_column(sa.Date, nullable=False)
    to_date: Mapped[datetime] = mapped_column(sa.Date, nullable=False)
    leave_type: Mapped[str] = mapped_column(sa.String, nullable=False)
    notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)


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


class EmployeeSchedule(BaseEntityMixin, Base):
    __tablename__ = "employee_schedules"
    __table_args__ = (
        sa.UniqueConstraint(
            "employee_id",
            "date",
            "start_time",
            "end_time",
            name="uq_employee_schedules_employee_date_slot",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[datetime] = mapped_column(sa.Date, nullable=False)
    start_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    end_time: Mapped[str] = mapped_column(sa.String, nullable=False)
    notes: Mapped[str | None] = mapped_column(sa.String, nullable=True)


class EmployeeScheduleService(Base):
    """Junction table — no timestamps needed."""

    __tablename__ = "employee_schedule_services"

    schedule_id: Mapped[str] = mapped_column(
        sa.String,
        sa.ForeignKey("employee_schedules.id", ondelete="CASCADE"),
        primary_key=True,
    )
    service_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )


class AvailabilityOverride(BaseEntityMixin, Base):
    __tablename__ = "availability_overrides"
    __table_args__ = (
        sa.UniqueConstraint(
            "employee_id",
            "date",
            name="uq_availability_overrides_employee_date",
        ),
    )

    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        sa.String, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[datetime] = mapped_column(sa.Date, nullable=False)
    is_day_off: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.false())
    start_time: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    end_time: Mapped[str | None] = mapped_column(sa.String, nullable=True)
    notes: Mapped[str | None] = mapped_column(sa.String, nullable=True)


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


class CustomerLink(Base):
    """No BaseEntityMixin — only created_at, no updated_at (immutable link)."""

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
    """Persisted duplicate-customer suggestion. Immutable once created; dismissal is in-place."""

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
