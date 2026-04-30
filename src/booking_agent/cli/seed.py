from __future__ import annotations

import asyncio

import click

from booking_agent.domain.auth.dao import UserDAO
from booking_agent.domain.auth.models import User, UserRole
from booking_agent.domain.auth.service import hash_password
from booking_agent.domain.availability.dao import AvailabilityRuleDAO
from booking_agent.domain.availability.models import AvailabilityRule
from booking_agent.domain.chat.dao import ConversationDAO, MessageDAO
from booking_agent.domain.chat.models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
    Platform,
)
from booking_agent.domain.customers.dao import CustomerDAO
from booking_agent.domain.customers.models import Customer
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.models import Employee
from booking_agent.domain.services.dao import ServiceDAO
from booking_agent.domain.services.models import Service
from booking_agent.infrastructure.database import Database
from booking_agent.settings import settings

_DAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

# ── Services ──────────────────────────────────────────────────────────────────

_SERVICES: list[tuple[str, str, int]] = [
    (
        "Classic Facial",
        "Deep cleansing facial with steam, extraction, and hydrating mask",
        60,
    ),
    (
        "Anti-Aging Facial",
        "Firming treatment with peptide serum, collagen mask, and facial massage",
        75,
    ),
    (
        "Brightening Facial",
        "Vitamin C infusion with enzyme exfoliation to even skin tone",
        60,
    ),
    (
        "Acne Clarifying Facial",
        "Salicylic acid exfoliation, clay mask, and blue-light therapy for acne-prone skin",  # noqa: E501
        75,
    ),
    (
        "Hydra Facial",
        "Multi-step treatment with vortex cleansing, peeling, extraction, and serum infusion",  # noqa: E501
        90,
    ),
    (
        "Eyebrow Shaping & Tint",
        "Professional brow shaping with tinting for defined brows",
        30,
    ),
    (
        "Eyelash Lift & Tint",
        "Semi-permanent lash lift with tinting for a wide-eyed look",
        45,
    ),
    (
        "LED Light Therapy",
        "Targeted LED wavelength treatment for skin rejuvenation and healing",
        30,
    ),
]

# ── Employees ─────────────────────────────────────────────────────────────────
# (name, email, phone, services_they_can_deliver (by index into _SERVICES))

_EMPLOYEES: list[tuple[str, str, str, list[int]]] = [
    (
        "Mei Lin",
        "mei.lin@glowspa.com",
        "+60123456781",
        [0, 1, 2, 4],  # Classic, Anti-Aging, Brightening, Hydra
    ),
    (
        "Aisha Rahman",
        "aisha.rahman@glowspa.com",
        "+60123456782",
        [0, 2, 3, 4],  # Classic, Brightening, Acne, Hydra
    ),
    (
        "Priya Nair",
        "priya.nair@glowspa.com",
        "+60123456783",
        [0, 1, 5, 6],  # Classic, Anti-Aging, Brow, Lash
    ),
    (
        "Sophie Chan",
        "sophie.chan@glowspa.com",
        "+60123456784",
        [3, 5, 6, 7],  # Acne, Brow, Lash, LED
    ),
]

# ── Per-employee availability rules ───────────────────────────────────────────
# (day_of_week, start_time, end_time)

_EMPLOYEE_RULES: dict[str, list[tuple[int, str, str]]] = {
    "mei.lin@glowspa.com": [
        (0, "09:00", "18:00"),
        (1, "09:00", "18:00"),
        (2, "09:00", "18:00"),
        (3, "09:00", "18:00"),
        (4, "09:00", "18:00"),
    ],
    "aisha.rahman@glowspa.com": [
        (1, "10:00", "19:00"),
        (2, "10:00", "19:00"),
        (3, "10:00", "19:00"),
        (4, "10:00", "19:00"),
        (5, "09:00", "17:00"),
    ],
    "priya.nair@glowspa.com": [
        (0, "09:00", "13:00"),
        (2, "09:00", "13:00"),
        (4, "09:00", "13:00"),
    ],
    "sophie.chan@glowspa.com": [
        (3, "12:00", "20:00"),
        (4, "12:00", "20:00"),
        (5, "10:00", "19:00"),
        (6, "10:00", "18:00"),
    ],
}

# ── Customers ─────────────────────────────────────────────────────────────────

_CUSTOMERS: list[tuple[str, str, str | None, str | None]] = [
    (
        "Sarah Tan",
        "sarah.tan@email.com",
        "+60187654321",
        "Sensitive skin — avoid fragranced products",
    ),
    (
        "Nurul Huda",
        "nurul.huda@email.com",
        "+60187654322",
        "Prefers afternoon appointments",
    ),
    ("Jessica Lim", "jessica.lim@email.com", "+60187654323", None),
    (
        "Fatimah Zahra",
        "fatimah.zahra@email.com",
        "+60187654324",
        "Acne-prone, on prescribed retinol",
    ),
    (
        "Chloe Wong",
        "chloe.wong@email.com",
        "+60187654325",
        "Regular monthly hydra facial client",
    ),
]

# ── Global fallback availability ──────────────────────────────────────────────

_GLOBAL_RULES: list[tuple[int, str, str]] = [
    (0, "09:00", "20:00"),
    (1, "09:00", "20:00"),
    (2, "09:00", "20:00"),
    (3, "09:00", "20:00"),
    (4, "09:00", "20:00"),
    (5, "09:00", "20:00"),
]

# ── Admin user ────────────────────────────────────────────────────────────────

_ADMIN_EMAIL = "admin@glowspa.com"
_ADMIN_PASSWORD = "glowspa2026"


@click.command()
def seed() -> None:
    """Seed Glow Spa demo data: services, employees, customers, availability rules, admin user, chat history."""  # noqa: E501
    asyncio.run(_seed())


async def _seed() -> None:
    db = Database(settings.postgres.dsn)
    db.connect()

    try:
        async with db.session() as session:
            svc_dao = ServiceDAO(session=session)
            emp_dao = EmployeeDAO(session=session)
            cust_dao = CustomerDAO(session=session)
            rule_dao = AvailabilityRuleDAO(session=session)
            user_dao = UserDAO(session=session)
            conv_dao = ConversationDAO(session=session)
            msg_dao = MessageDAO(session=session)

            # ── Services ──────────────────────────────────────────────────────
            click.echo("\n── Services ──────────────────────────────────────────")
            service_objects: list[Service] = []
            existing_services = {s.name: s for s in await svc_dao.list_all()}

            for name, description, duration in _SERVICES:
                if name in existing_services:
                    click.echo(f"  skip  {name}")
                    service_objects.append(existing_services[name])
                else:
                    svc = Service.new(name, description, duration)
                    await svc_dao.create(svc)
                    service_objects.append(svc)
                    click.echo(f"  added {name} ({duration} min)")

            # ── Employees + service assignments ───────────────────────────────
            click.echo("\n── Employees ─────────────────────────────────────────")
            employee_objects: dict[str, Employee] = {}
            existing_employees = {e.email: e for e in await emp_dao.list_all(include_inactive=True)}

            for name, email, phone, svc_indices in _EMPLOYEES:
                if email in existing_employees:
                    click.echo(f"  skip  {name} ({email})")
                    emp = existing_employees[email]
                else:
                    emp = Employee.new(name=name, email=email, phone=phone)
                    await emp_dao.create(emp)
                    click.echo(f"  added {name} ({email})")
                employee_objects[email] = emp

                assigned = set(await emp_dao.list_services(emp.id))
                for idx in svc_indices:
                    svc_id = service_objects[idx].id
                    if svc_id not in assigned:
                        await emp_dao.assign_service(emp.id, svc_id)
                        click.echo(f"         → assigned: {service_objects[idx].name}")

            # ── Per-employee availability rules ───────────────────────────────
            click.echo("\n── Availability Rules ────────────────────────────────")
            from sqlalchemy import select
            from booking_agent.infrastructure.orm import (
                AvailabilityRule as AvailabilityRuleORM,
            )

            for email, rules in _EMPLOYEE_RULES.items():
                emp = employee_objects[email]

                result = await session.execute(
                    select(AvailabilityRuleORM).where(AvailabilityRuleORM.employee_id == emp.id)
                )
                existing_days = {row.day_of_week for row in result.scalars().all()}

                added_count = 0
                for day, start, end in rules:
                    if day not in existing_days:
                        rule = AvailabilityRule.new(day, start, end, employee_id=emp.id)
                        await rule_dao.create(rule)
                        added_count += 1

                await session.commit()
                if added_count:
                    click.echo(f"  {emp.name}: added {added_count} rule(s)")
                else:
                    click.echo(f"  {emp.name}: rules already exist")

            # ── Global fallback rules ─────────────────────────────────────────
            click.echo("\n── Global Availability Rules (fallback) ──────────────")
            result = await session.execute(
                select(AvailabilityRuleORM).where(AvailabilityRuleORM.employee_id.is_(None))
            )
            existing_global_days = {row.day_of_week for row in result.scalars().all()}

            added_count = 0
            for day, start, end in _GLOBAL_RULES:
                if day not in existing_global_days:
                    rule = AvailabilityRule.new(day, start, end)
                    await rule_dao.create(rule)
                    added_count += 1

            if added_count:
                click.echo(f"  added {added_count} global rule(s) (Mon–Sat 09:00–20:00)")
            else:
                click.echo("  global rules already exist")

            # ── Customers ─────────────────────────────────────────────────────
            click.echo("\n── Customers ─────────────────────────────────────────")
            existing_customers = {
                c.email: c for c in await cust_dao.list_all(include_inactive=True)
            }
            customer_objects: dict[str, Customer] = {}

            for name, email, phone, notes in _CUSTOMERS:
                if email in existing_customers:
                    click.echo(f"  skip  {name} ({email})")
                    customer_objects[email] = existing_customers[email]
                else:
                    customer = Customer.new(name=name, email=email, phone=phone, notes=notes)
                    await cust_dao.create(customer)
                    customer_objects[email] = customer
                    click.echo(f"  added {name} ({email})")

            # ── Admin user ─────────────────────────────────────────────────────
            click.echo("\n── Admin User ────────────────────────────────────────")
            existing_admin = await user_dao.get_by_email(_ADMIN_EMAIL)
            if existing_admin:
                click.echo(f"  skip  {_ADMIN_EMAIL} (already exists)")
            else:
                admin = User.new(
                    email=_ADMIN_EMAIL,
                    password_hash=hash_password(_ADMIN_PASSWORD),
                    role=UserRole.ADMIN,
                )
                await user_dao.create(admin)
                click.echo(f"  added {_ADMIN_EMAIL} (password: {_ADMIN_PASSWORD})")

            # ── Chat seed data ─────────────────────────────────────────────────
            click.echo("\n── Chat History ──────────────────────────────────────")
            await _seed_chat(
                conv_dao=conv_dao,
                msg_dao=msg_dao,
                customer_objects=customer_objects,
            )

            click.echo("\n── Meta Template Configs ──────────────────────────────")
            await _seed_meta_configs(session)

            click.echo("\n✓ Seed complete.")

    finally:
        await db.close()


async def _seed_chat(
    conv_dao: ConversationDAO,
    msg_dao: MessageDAO,
    customer_objects: dict[str, Customer],
) -> None:
    """Seed chat history (resolved) and live queue (pending_human) conversations."""

    sarah = customer_objects.get("sarah.tan@email.com")
    nurul = customer_objects.get("nurul.huda@email.com")
    fatimah = customer_objects.get("fatimah.zahra@email.com")

    # ── Resolved conversation: Sarah booked successfully ──────────────────────
    if sarah:
        existing = await conv_dao.list_by_customer(sarah.id)
        if existing:
            click.echo(f"  skip  resolved conversation for {sarah.name}")
        else:
            conv = Conversation.new(customer_id=sarah.id, platform=Platform.WEB)
            conv.status = ConversationStatus.RESOLVED
            await conv_dao.create(conv)
            for role, content in [
                (
                    MessageRole.CUSTOMER,
                    "Hi! I'd like to book a Classic Facial for this Saturday.",
                ),
                (
                    MessageRole.ASSISTANT,
                    "Of course! I can see Aisha Rahman and Priya Nair are available this Saturday. Aisha has a slot at 10:00 and Priya at 11:00. Which would you prefer?",  # noqa: E501
                ),
                (MessageRole.CUSTOMER, "Aisha at 10:00 please!"),
                (
                    MessageRole.ASSISTANT,
                    "Done! I've booked your Classic Facial with Aisha Rahman this Saturday at 10:00 AM. See you then!",  # noqa: E501
                ),
            ]:
                await msg_dao.create(Message.new(conv.id, role, content))
            click.echo(f"  added resolved conversation for {sarah.name}")

    # ── Resolved conversation: Nurul rescheduled ──────────────────────────────
    if nurul:
        existing = await conv_dao.list_by_customer(nurul.id)
        if existing:
            click.echo(f"  skip  resolved conversation for {nurul.name}")
        else:
            conv = Conversation.new(customer_id=nurul.id, platform=Platform.WEB)
            conv.status = ConversationStatus.RESOLVED
            await conv_dao.create(conv)
            for role, content in [
                (
                    MessageRole.CUSTOMER,
                    "Hello, can I reschedule my appointment from Tuesday to Thursday afternoon?",  # noqa: E501
                ),
                (
                    MessageRole.ASSISTANT,
                    "Sure! I see you have a Brightening Facial on Tuesday at 2 PM. I can move it to Thursday — Aisha is free at 3 PM or 4 PM. Which works better?",  # noqa: E501
                ),
                (MessageRole.CUSTOMER, "4 PM Thursday please."),
                (
                    MessageRole.ASSISTANT,
                    "All done! Your Brightening Facial has been moved to Thursday at 4:00 PM with Aisha Rahman. Enjoy!",  # noqa: E501
                ),
            ]:
                await msg_dao.create(Message.new(conv.id, role, content))
            click.echo(f"  added resolved conversation for {nurul.name}")

    # ── Live queue: Fatimah escalated (pending_human) ─────────────────────────
    if fatimah:
        existing = await conv_dao.list_by_customer(fatimah.id)
        if existing:
            click.echo(f"  skip  pending_human conversation for {fatimah.name}")
        else:
            conv = Conversation.new(customer_id=fatimah.id, platform=Platform.WEB)
            conv.status = ConversationStatus.PENDING_HUMAN
            conv.handover_summary = (
                "Customer wants to confirm salicylic acid peel is safe to combine "
                "with prescribed retinol before booking the Acne Clarifying Facial."
            )
            await conv_dao.create(conv)
            for role, content in [
                (
                    MessageRole.CUSTOMER,
                    "Hi, I want to book the Acne Clarifying Facial.",
                ),
                (
                    MessageRole.ASSISTANT,
                    "Happy to help! I should mention that the Acne Clarifying Facial uses a salicylic acid peel. Are you currently using any prescription skin treatments?",  # noqa: E501
                ),
                (
                    MessageRole.CUSTOMER,
                    "Yes, I'm on retinol prescribed by my dermatologist. Is that okay?",
                ),
                (
                    MessageRole.ASSISTANT,
                    "That's an important question — combining retinol with a salicylic acid peel can sometimes cause increased sensitivity. I'm not able to give medical advice on this, so I'd like to connect you with one of our therapists to discuss your skin's suitability first. Is that okay?",  # noqa: E501
                ),
                (MessageRole.CUSTOMER, "Yes please, I'd like to speak to someone."),
                (
                    MessageRole.ASSISTANT,
                    "I'm connecting you with a member of our team. They'll be with you shortly.",  # noqa: E501
                ),
            ]:
                await msg_dao.create(Message.new(conv.id, role, content))
            click.echo(f"  added pending_human conversation for {fatimah.name}")


async def _seed_meta_configs(session) -> None:
    """Seed default Meta/WhatsApp template config rows."""
    from booking_agent.domain.templates.dao import MetaTemplateConfigDAO

    meta_dao = MetaTemplateConfigDAO(session)
    event_types = [
        "booking_confirmation",
        "booking_cancellation",
        "appointment_updated",
        "appointment_reminder",
        "re_engagement",
    ]
    for event_type in event_types:
        existing = await meta_dao.get_by_event_type(event_type)
        if existing is not None:
            click.echo(f"  skip  meta_template_config/{event_type} (already exists)")
            continue
        if settings.meta is None:
            template_name = event_type
            language_code = "en_US"
        else:
            template_name = getattr(settings.meta, f"template_{event_type}", None) or event_type
            language_code = settings.meta.template_language_code
        await meta_dao.upsert(
            event_type=event_type,
            template_name=template_name,
            language_code=language_code,
        )
        click.echo(f"  added meta_template_config/{event_type}")

