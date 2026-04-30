from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime

from booking_agent.infrastructure.mixin import BaseEntityMixin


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
