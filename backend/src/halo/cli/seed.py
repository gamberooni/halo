from __future__ import annotations  # noqa: E501 — seed data contains long string literals

import asyncio
import os
import secrets
from datetime import date, datetime, timedelta, UTC
from zoneinfo import ZoneInfo

import click

from halo.domain.appointments.dao import AppointmentDAO
from halo.domain.appointments.models import Appointment, AppointmentStatus
from halo.domain.auth.dao import UserDAO
from halo.domain.auth.models import User, UserRole
from halo.domain.auth.service import hash_password
from halo.domain.availability.dao import AvailabilityRuleDAO
from halo.domain.availability.models import AvailabilityRule
from halo.domain.chat.dao import ConversationDAO, MessageDAO
from halo.domain.chat.models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
    Platform,
)
from halo.domain.blasts.dao import BlastDAO, BlastRecipientDAO
from halo.domain.blasts.models import (
    Blast,
    BlastRecipient,
    BlastStatus,
    DeliveryStatus,
    RecipientSource,
    RecipientStatus,
)
from halo.domain.closures.models import BusinessClosure, ClosureType
from halo.domain.closures.dao import BusinessClosureDAO
from halo.domain.customers.dao import CustomerDAO, CustomerLinkDAO
from halo.domain.customers.models import Customer
from halo.domain.customers.suggestion_store import MergeSuggestionDAO
from halo.domain.employees.dao import EmployeeDAO
from halo.domain.employees.models import Employee
from halo.domain.leaves.dao import EmployeeLeaveDAO
from halo.domain.leaves.models import EmployeeLeave, LeaveType
from halo.domain.outlets.dao import OutletDAO
from halo.domain.outlets.models import Outlet
from halo.domain.services.dao import ServiceDAO
from halo.domain.services.models import Service
from halo.domain.templates.dao import ReplySnippetDAO
from halo.domain.templates.models import ReplySnippet
from halo.infrastructure.database import Database
from halo.settings import settings

_TZ = ZoneInfo(settings.timezone)


def _dt(d: date, hour: int, minute: int = 0) -> datetime:
    """Local datetime for a given date and time."""
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=_TZ)


def _today() -> date:
    return datetime.now(_TZ).date()


# ── Services ──────────────────────────────────────────────────────────────────

_SERVICES: list[tuple[str, str, int]] = [
    ("Classic Facial", "Deep cleansing facial with steam, extraction, and hydrating mask", 60),
    (
        "Anti-Aging Facial",
        "Firming treatment with peptide serum, collagen mask, and facial massage",
        75,
    ),
    ("Brightening Facial", "Vitamin C infusion with enzyme exfoliation to even skin tone", 60),
    (
        "Acne Clarifying Facial",
        "Salicylic acid exfoliation, clay mask, and blue-light therapy for acne-prone skin",
        75,
    ),
    (
        "Hydra Facial",
        "Multi-step treatment with vortex cleansing, peeling, extraction, and serum infusion",
        90,
    ),
    ("Eyebrow Shaping & Tint", "Professional brow shaping with tinting for defined brows", 30),
    ("Eyelash Lift & Tint", "Semi-permanent lash lift with tinting for a wide-eyed look", 45),
    (
        "LED Light Therapy",
        "Targeted LED wavelength treatment for skin rejuvenation and healing",
        30,
    ),
    ("Scalp Treatment", "Deep nourishing scalp massage with essential oil infusion", 45),
]

# ── Employees ─────────────────────────────────────────────────────────────────
# (name, email, phone, service_indices)

_EMPLOYEES: list[tuple[str, str, str, list[int]]] = [
    ("Mei Lin", "mei.lin@glowspa.com", "+60123456781", [0, 1, 2, 4]),  # KLCC
    ("Aisha Rahman", "aisha.rahman@glowspa.com", "+60123456782", [0, 2, 3, 4]),  # KLCC + Bangsar
    ("Priya Nair", "priya.nair@glowspa.com", "+60123456783", [0, 1, 5, 6]),  # KLCC
    ("Sophie Chan", "sophie.chan@glowspa.com", "+60123456784", [3, 5, 6, 7]),  # Bangsar
    ("Zara Abdullah", "zara.abdullah@glowspa.com", "+60123456785", [4, 7, 8]),  # Bangsar
]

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
        (0, "09:00", "17:00"),
        (2, "09:00", "17:00"),
        (4, "09:00", "17:00"),
        (5, "09:00", "14:00"),
    ],
    "sophie.chan@glowspa.com": [
        (1, "11:00", "20:00"),
        (3, "11:00", "20:00"),
        (4, "11:00", "20:00"),
        (5, "10:00", "19:00"),
        (6, "10:00", "18:00"),
    ],
    "zara.abdullah@glowspa.com": [
        (0, "12:00", "20:00"),
        (2, "12:00", "20:00"),
        (4, "12:00", "20:00"),
        (5, "10:00", "18:00"),
        (6, "10:00", "18:00"),
    ],
}

_GLOBAL_RULES: list[tuple[int, str, str]] = [
    (0, "09:00", "20:00"),
    (1, "09:00", "20:00"),
    (2, "09:00", "20:00"),
    (3, "09:00", "20:00"),
    (4, "09:00", "20:00"),
    (5, "09:00", "20:00"),
]

# ── Outlets ───────────────────────────────────────────────────────────────────
# (name, address, phone)
_OUTLETS: list[tuple[str, str, str]] = [
    ("Glow Spa KLCC", "Level 2, Suria KLCC, Kuala Lumpur", "+60 3-2382 8800"),
    ("Glow Spa Bangsar", "12 Jalan Telawi 3, Bangsar, Kuala Lumpur", "+60 3-2287 6688"),
]

_OUTLET_EMP_ASSIGNMENTS: dict[str, list[str]] = {
    "mei.lin@glowspa.com": ["Glow Spa KLCC"],
    "aisha.rahman@glowspa.com": ["Glow Spa KLCC", "Glow Spa Bangsar"],
    "priya.nair@glowspa.com": ["Glow Spa KLCC"],
    "sophie.chan@glowspa.com": ["Glow Spa Bangsar"],
    "zara.abdullah@glowspa.com": ["Glow Spa Bangsar"],
}

# Services disabled at certain outlets: (outlet_name, service_name, is_active)
_OUTLET_SERVICE_OVERRIDES: list[tuple[str, str, bool]] = [
    ("Glow Spa KLCC", "Scalp Treatment", False),  # KLCC doesn't offer scalp treatment
    (
        "Glow Spa Bangsar",
        "Anti-Aging Facial",
        False,
    ),  # Bangsar specialises in brightening, not anti-aging
]

# ── Customers ─────────────────────────────────────────────────────────────────
# (name, email, phone, notes)

_CUSTOMERS: list[tuple[str, str, str | None, str | None]] = [
    (
        "Sarah Tan",
        "sarah.tan@email.com",
        "+60187654321",
        "Sensitive skin — avoid fragranced products",
    ),
    ("Nurul Huda", "nurul.huda@email.com", "+60187654322", "Prefers afternoon appointments"),
    ("Jessica Lim", "jessica.lim@email.com", "+60187654323", None),
    (
        "Fatimah Zahra",
        "fatimah.zahra@email.com",
        "+60187654324",
        "Acne-prone, on prescribed retinol",
    ),
    ("Chloe Wong", "chloe.wong@email.com", "+60187654325", "Regular monthly hydra facial client"),
    (
        "Rachel Ng",
        "rachel.ng@email.com",
        "+60187654326",
        "First-time customer, referred by Sarah Tan",
    ),
    ("Nadia Aziz", "nadia.aziz@email.com", "+60187654327", "Prefers Bangsar branch, evening slots"),
    (
        "Tan Wei Ling",
        "wei.ling@email.com",
        "+60187654328",
        "Monthly LED therapy + eyebrow tint combo",
    ),
    # ── Duplicate identities (for testing customer identity linking) ──────────
    (
        "Sarah T.",
        "sarah.t@gmail.com",
        "+60187654321",
        None,
    ),
    (
        "Jess Lim",
        "jess.lim@email.com",
        "+60187654329",
        None,
    ),
    (
        "Nurul H.",
        "nurul.h@gmail.com",
        "+60187654322",
        None,
    ),
    (
        "Chloe W.",
        "chloe.w@hotmail.com",
        "+60187654325",
        "Wants hydra facial promo updates",
    ),
]

# ── Users ─────────────────────────────────────────────────────────────────────


def _seed_password(env_var: str) -> str:
    """Get seed password from environment, or generate a random one."""
    password = os.getenv(env_var)
    if password:
        return password
    random_pw = secrets.token_urlsafe(16)
    click.echo(f"  [!] {env_var} not set — using random password: {random_pw}")
    click.echo(f"  Set {env_var} to use a known password next time.")
    return random_pw


_ADMIN_EMAIL = "admin@glowspa.com"
_ADMIN_PASSWORD = _seed_password("HALO__SEED_ADMIN_PASSWORD")
_OUTLET_ADMIN_EMAIL = "manager.klcc@glowspa.com"
_OUTLET_ADMIN_PASS = _seed_password("HALO__SEED_OUTLET_ADMIN_PASSWORD")
_OUTLET_ADMIN_EMP = "mei.lin@glowspa.com"
_OUTLET_ADMIN2_EMAIL = "manager.multi@glowspa.com"
_OUTLET_ADMIN2_PASS = _seed_password("HALO__SEED_OUTLET_ADMIN2_PASSWORD")
_OUTLET_ADMIN2_EMP = "aisha.rahman@glowspa.com"
_STAFF_EMAIL = "staff.aisha@glowspa.com"
_STAFF_PASS = _seed_password("HALO__SEED_STAFF_PASSWORD")
_STAFF_EMP = "aisha.rahman@glowspa.com"

# ── Reply Snippets ────────────────────────────────────────────────────────────
# (title, category, locale, content)

_REPLY_SNIPPETS: list[tuple[str, str, str, str]] = [
    # ── Greetings ─────────────────────────────────────────────────────────────
    (
        "Welcome greeting",
        "greeting",
        "en_US",
        "Hi there! Welcome to Glow Spa 😊 How can I assist you today?",
    ),
    (
        "Return customer greeting",
        "greeting",
        "en_US",
        "Welcome back! It's lovely to hear from you again. How can we help you today?",
    ),
    (
        "Good morning greeting",
        "greeting",
        "en_US",
        "Good morning! Thank you for reaching out to Glow Spa. What can we help you with today?",
    ),
    # ── Booking ───────────────────────────────────────────────────────────────
    (
        "Booking confirmed",
        "booking",
        "en_US",
        "Your appointment has been confirmed! 🎉 Please arrive 5–10 minutes early so we can prepare for your session. We look forward to seeing you!",
    ),
    (
        "Booking rescheduled",
        "booking",
        "en_US",
        "Your appointment has been successfully rescheduled. You'll receive a confirmation shortly. Let us know if you need anything else!",
    ),
    (
        "Booking cancelled",
        "booking",
        "en_US",
        "Your appointment has been cancelled as requested. We're sorry to see you go — please don't hesitate to book again whenever you're ready. 💛",
    ),
    (
        "Ask for preferred date and time",
        "booking",
        "en_US",
        "Could you let us know your preferred date and time? We'll check availability and get back to you right away.",
    ),
    (
        "Ask for service preference",
        "booking",
        "en_US",
        "Which service are you interested in? Our most popular treatments are the Classic Facial, Hydra Facial, and Anti-Aging Facial. Let me know and I'll find the best slot for you.",
    ),
    (
        "Fully booked — offer alternatives",
        "booking",
        "en_US",
        "Unfortunately that slot is fully booked. However, we have availability on {alternative_dates}. Would any of those work for you?",
    ),
    (
        "Deposit reminder",
        "booking",
        "en_US",
        "A reminder that a deposit of {deposit_amount} is required to secure your booking. Please make payment by {payment_deadline} to confirm your appointment.",
    ),
    # ── Appointment reminders ─────────────────────────────────────────────────
    (
        "Same-day reminder",
        "reminder",
        "en_US",
        "Just a friendly reminder that your {service_name} appointment is today at {time} with {therapist_name} at our {outlet_name} outlet. See you soon! 🌸",
    ),
    (
        "Next-day reminder",
        "reminder",
        "en_US",
        "Looking forward to seeing you tomorrow! Your {service_name} is booked for {time} with {therapist_name}. If you need to reschedule, please let us know as soon as possible.",
    ),
    (
        "Pre-appointment prep — facial",
        "reminder",
        "en_US",
        "To get the most out of your facial, we recommend arriving with a clean face (no heavy makeup). Stay hydrated and avoid sun exposure for 24 hours beforehand. See you soon!",
    ),
    # ── Escalation / handover ─────────────────────────────────────────────────
    (
        "Connecting to therapist",
        "escalation",
        "en_US",
        "I'd like to connect you with one of our therapists who can better assist with your question. Please hold on — someone will be with you shortly.",
    ),
    (
        "Sensitive skin question",
        "escalation",
        "en_US",
        "Thank you for sharing that. For customers with sensitive skin or active skin conditions, we always recommend a quick consultation with our therapist before booking. I'm connecting you now.",
    ),
    (
        "Medical / allergy question",
        "escalation",
        "en_US",
        "That's an important question. For any concerns related to allergies or medical conditions, I'd like to connect you with our senior therapist to ensure we recommend the safest treatment for you.",
    ),
    (
        "Complaint acknowledgement",
        "escalation",
        "en_US",
        "I'm really sorry to hear about your experience. This is not the standard we hold ourselves to and we want to make it right. Let me connect you with our team immediately.",
    ),
    # ── Skin concerns ─────────────────────────────────────────────────────────
    (
        "Acne skin advice",
        "skin_advice",
        "en_US",
        "For acne-prone skin, we recommend our Acne Clarifying Facial which uses salicylic acid and blue-light therapy. Please avoid using retinol or strong exfoliants 72 hours before your appointment.",
    ),
    (
        "Sensitive skin advice",
        "skin_advice",
        "en_US",
        "For sensitive skin, our Classic Facial and LED Light Therapy are the gentlest options. We use fragrance-free, hypoallergenic products. Please let your therapist know about any known sensitivities on arrival.",
    ),
    (
        "Anti-aging recommendation",
        "skin_advice",
        "en_US",
        "For anti-aging concerns, our Anti-Aging Facial with peptide serum and collagen mask is highly recommended. For enhanced results, consider pairing it with a series of LED Light Therapy sessions.",
    ),
    (
        "Post-treatment care",
        "skin_advice",
        "en_US",
        "After your treatment, please avoid direct sun exposure, heavy makeup, and exfoliants for at least 24 hours. Apply SPF 50+ sunscreen when going outdoors. Your skin may appear slightly flushed — this is completely normal.",
    ),
    # ── General enquiries ─────────────────────────────────────────────────────
    (
        "Operating hours",
        "enquiry",
        "en_US",
        "Our outlets are open Monday to Saturday, 10:00 AM – 8:00 PM, and Sunday 10:00 AM – 6:00 PM. Public holidays may vary — check our latest announcements for updates.",
    ),
    (
        "Parking info — KLCC",
        "enquiry",
        "en_US",
        "Glow Spa KLCC is located on Level 2 of Suria KLCC. Parking is available in the KLCC car park (entrance off Jalan P. Ramlee). The first 2 hours are complimentary with a minimum purchase.",
    ),
    (
        "Parking info — Bangsar",
        "enquiry",
        "en_US",
        "Glow Spa Bangsar is on Jalan Telawi 3. Street parking is available nearby. We also recommend the Bangsar Shopping Centre car park, a short 3-minute walk away.",
    ),
    (
        "Price enquiry",
        "enquiry",
        "en_US",
        "Our treatment prices range from RM 80 for express treatments (30 min) to RM 280 for our signature Hydra Facial (90 min). Would you like a full price list or a recommendation based on your skin concerns?",
    ),
    (
        "Gift voucher enquiry",
        "enquiry",
        "en_US",
        "Yes, we offer gift vouchers! 🎁 They're available in denominations of RM 100, RM 200, and RM 500 and can be redeemed at any of our outlets. Would you like to purchase one?",
    ),
    # ── Closing ───────────────────────────────────────────────────────────────
    (
        "Resolve and close",
        "closing",
        "en_US",
        "I'm glad we could help! Is there anything else you'd like to know? If not, we'll close this chat — feel free to reach out anytime. Have a lovely day! 🌟",
    ),
    (
        "Follow-up after treatment",
        "closing",
        "en_US",
        "We hope you enjoyed your treatment today! 🌸 We'd love to hear your feedback. If you have any questions about your post-care routine, don't hesitate to reach out.",
    ),
    (
        "No response — closing",
        "closing",
        "en_US",
        "It seems we haven't heard from you in a while. We'll go ahead and close this chat for now — if you need anything at all, please feel free to start a new conversation. Take care! 😊",
    ),
]

# ── Blast messages ────────────────────────────────────────────────────────────
# Each entry: (platform, message_type, message_body, status, recipient_emails, delivery_mix)
# delivery_mix: list of (RecipientStatus, DeliveryStatus|None) — one per recipient

_BLASTS: list[dict] = [
    {
        "platform": "whatsapp",
        "message_type": "text",
        "status": BlastStatus.COMPLETE,
        "message_body": (
            "💐 Happy Mother's Day from all of us at Glow Spa! "
            "Treat the special woman in your life (or yourself!) to a relaxing facial this weekend. "
            "Book now and enjoy 15% off all facial treatments — use code MAMA15. "
            "Valid this Saturday & Sunday only. Reply to book! 🌸"
        ),
        "filter_criteria": {"segments": ["all_customers"]},
        "title": "Mother's Day Promo",
        "recipients": [
            ("sarah.tan@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("nurul.huda@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("jessica.lim@email.com", RecipientStatus.SENT, DeliveryStatus.DELIVERED),
            ("fatimah.zahra@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("chloe.wong@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("rachel.ng@email.com", RecipientStatus.SENT, DeliveryStatus.DELIVERED),
            ("nadia.aziz@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("wei.ling@email.com", RecipientStatus.SENT, DeliveryStatus.DELIVERED),
        ],
    },
    {
        "platform": "whatsapp",
        "message_type": "text",
        "status": BlastStatus.COMPLETE,
        "message_body": (
            "Selamat Hari Raya Aidilfitri! 🌙✨ "
            "Wishing you and your loved ones a blessed celebration. "
            "We'll be back on 5th May — can't wait to welcome you back. "
            "Pre-book your post-Raya facial now to guarantee your slot! 💛"
        ),
        "filter_criteria": {"segments": ["all_customers"]},
        "title": "Raya Re-engagement",
        "recipients": [
            ("sarah.tan@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("nurul.huda@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("jessica.lim@email.com", RecipientStatus.FAILED, None),
            ("fatimah.zahra@email.com", RecipientStatus.SENT, DeliveryStatus.DELIVERED),
            ("chloe.wong@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("rachel.ng@email.com", RecipientStatus.SKIPPED, None),
            ("nadia.aziz@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("wei.ling@email.com", RecipientStatus.SENT, DeliveryStatus.DELIVERED),
        ],
    },
    {
        "platform": "whatsapp",
        "message_type": "text",
        "status": BlastStatus.DRAFT,
        "message_body": (
            "🌿 New at Glow Spa Bangsar — Scalp Treatment is now available! "
            "A deep nourishing scalp massage with essential oil infusion, perfect for stress relief and hair health. "
            "Book your first session at an introductory price of RM 120 (usual RM 150). "
            "Limited slots — reply to book!"
        ),
        "filter_criteria": {"outlet": "Glow Spa Bangsar"},
        "title": "Bangsar — Scalp Treatment Launch",
        "recipients": [
            ("nadia.aziz@email.com", RecipientStatus.PENDING, None),
            ("chloe.wong@email.com", RecipientStatus.PENDING, None),
            ("wei.ling@email.com", RecipientStatus.PENDING, None),
        ],
    },
    {
        "platform": "whatsapp",
        "message_type": "text",
        "status": BlastStatus.DRAFT,
        "message_body": (
            "📢 Important notice: Glow Spa KLCC will be temporarily closed from 22–24 May for outlet renovations. "
            "We're upgrading our treatment rooms to serve you even better! "
            "During this period, our Bangsar outlet remains open as usual. "
            "Please reschedule any appointments within this window — we apologise for the inconvenience. 🙏"
        ),
        "filter_criteria": {"outlet": "Glow Spa KLCC"},
        "title": "KLCC Closure Notice — Renovation",
        "recipients": [
            ("sarah.tan@email.com", RecipientStatus.PENDING, None),
            ("nurul.huda@email.com", RecipientStatus.PENDING, None),
            ("jessica.lim@email.com", RecipientStatus.PENDING, None),
            ("fatimah.zahra@email.com", RecipientStatus.PENDING, None),
            ("rachel.ng@email.com", RecipientStatus.PENDING, None),
        ],
    },
    {
        "platform": "messenger",
        "message_type": "text",
        "status": BlastStatus.COMPLETE,
        "message_body": (
            "✨ Monthly newsletter — May Edition!\n\n"
            "This month we're loving: the Hydra Facial for post-holiday skin recovery. "
            "Did you know you can book our LED Light Therapy as a standalone 30-min add-on? "
            "Perfect for a quick lunchtime glow. "
            "Check our website for May availability and new combo packages. See you soon! 💛"
        ),
        "filter_criteria": {"platform": "messenger"},
        "title": "May Newsletter — Messenger",
        "recipients": [
            ("jessica.lim@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
            ("nadia.aziz@email.com", RecipientStatus.SENT, DeliveryStatus.DELIVERED),
            ("rachel.ng@email.com", RecipientStatus.SENT, DeliveryStatus.READ),
        ],
    },
]


@click.command()
def seed() -> None:
    """Seed Glow Spa demo data covering all features."""
    asyncio.run(_seed())


async def _seed() -> None:  # noqa: C901
    db = Database(settings.postgres.dsn)
    db.connect()

    try:
        async with db.session() as session:
            from sqlalchemy import select
            from halo.infrastructure.orm import (
                AvailabilityRule as AvailabilityRuleORM,
                OutletService as OutletServiceORM,
            )

            svc_dao = ServiceDAO(session=session)
            emp_dao = EmployeeDAO(session=session)
            cust_dao = CustomerDAO(session=session)
            rule_dao = AvailabilityRuleDAO(session=session)
            user_dao = UserDAO(session=session)
            conv_dao = ConversationDAO(session=session)
            msg_dao = MessageDAO(session=session)
            outlet_dao = OutletDAO(session=session)
            appt_dao = AppointmentDAO(session=session)
            leave_dao = EmployeeLeaveDAO(session=session)
            closure_dao = BusinessClosureDAO(session=session)
            blast_dao = BlastDAO(session=session)
            recip_dao = BlastRecipientDAO(session=session)
            snippet_dao = ReplySnippetDAO(session=session)

            today = _today()

            # ── Services ──────────────────────────────────────────────────────
            click.echo("\n── Services ──────────────────────────────────────────")
            service_objects: list[Service] = []
            existing_services = {s.name: s for s in await svc_dao.list_all(include_inactive=True)}

            for name, description, duration in _SERVICES:
                if name in existing_services:
                    click.echo(f"  skip  {name}")
                    service_objects.append(existing_services[name])
                else:
                    svc = Service.new(name, description, duration)
                    await svc_dao.create(svc)
                    service_objects.append(svc)
                    click.echo(f"  added {name} ({duration} min)")

            svc_by_name = {s.name: s for s in service_objects}

            # ── Employees ─────────────────────────────────────────────────────
            click.echo("\n── Employees ─────────────────────────────────────────")
            employee_objects: dict[str, Employee] = {}
            existing_employees = {e.email: e for e in await emp_dao.list_all(include_inactive=True)}

            for name, email, phone, svc_indices in _EMPLOYEES:
                if email in existing_employees:
                    click.echo(f"  skip  {name}")
                    emp = existing_employees[email]
                else:
                    emp = Employee.new(name=name, email=email, phone=phone)
                    await emp_dao.create(emp)
                    click.echo(f"  added {name}")
                employee_objects[email] = emp

                assigned = set(await emp_dao.list_services(emp.id))
                for idx in svc_indices:
                    svc_id = service_objects[idx].id
                    if svc_id not in assigned:
                        await emp_dao.assign_service(emp.id, svc_id)

            # ── Availability rules ─────────────────────────────────────────────
            click.echo("\n── Availability Rules ────────────────────────────────")
            for email, rules in _EMPLOYEE_RULES.items():
                emp = employee_objects[email]
                result = await session.execute(
                    select(AvailabilityRuleORM).where(AvailabilityRuleORM.employee_id == emp.id)
                )
                existing_days = {row.day_of_week for row in result.scalars().all()}
                added = 0
                for day, start, end in rules:
                    if day not in existing_days:
                        await rule_dao.create(
                            AvailabilityRule.new(day, start, end, employee_id=emp.id)
                        )
                        added += 1
                await session.commit()
                click.echo(
                    f"  {emp.name}: {'added ' + str(added) + ' rule(s)' if added else 'already exists'}"
                )

            result = await session.execute(
                select(AvailabilityRuleORM).where(AvailabilityRuleORM.employee_id.is_(None))
            )
            existing_global = {row.day_of_week for row in result.scalars().all()}
            added = 0
            for day, start, end in _GLOBAL_RULES:
                if day not in existing_global:
                    await rule_dao.create(AvailabilityRule.new(day, start, end))
                    added += 1
            await session.commit()
            click.echo(f"  global rules: {'added ' + str(added) if added else 'already exist'}")

            # ── Customers ─────────────────────────────────────────────────────
            click.echo("\n── Customers ─────────────────────────────────────────")
            existing_customers = {
                c.email: c for c in await cust_dao.list_all(include_inactive=True)
            }
            customer_objects: dict[str, Customer] = {}

            for name, email, phone, notes in _CUSTOMERS:
                if email in existing_customers:
                    click.echo(f"  skip  {name}")
                    customer_objects[email] = existing_customers[email]
                else:
                    c = Customer.new(name=name, email=email, phone=phone, notes=notes)
                    await cust_dao.create(c)
                    customer_objects[email] = c
                    click.echo(f"  added {name}")

            # ── Customer Links ──────────────────────────────────────────────────
            click.echo("\n── Customer Links ─────────────────────────────────────")
            await _seed_customer_links(session, customer_objects)

            # ── Users ──────────────────────────────────────────────────────────
            click.echo("\n── Users ─────────────────────────────────────────────")
            for email, password, role, emp_email in [
                (_ADMIN_EMAIL, _ADMIN_PASSWORD, UserRole.ADMIN, None),
                (_OUTLET_ADMIN_EMAIL, _OUTLET_ADMIN_PASS, UserRole.OUTLET_ADMIN, _OUTLET_ADMIN_EMP),
                (
                    _OUTLET_ADMIN2_EMAIL,
                    _OUTLET_ADMIN2_PASS,
                    UserRole.OUTLET_ADMIN,
                    _OUTLET_ADMIN2_EMP,
                ),
                (_STAFF_EMAIL, _STAFF_PASS, UserRole.STAFF, _STAFF_EMP),
            ]:
                emp_id = employee_objects[emp_email].id if emp_email else None
                existing = await user_dao.get_by_email(email)
                if existing:
                    existing.password_hash = hash_password(password)
                    existing.must_change_password = False
                    await user_dao.update(existing)
                    click.echo(f"  synced {email}")
                else:
                    u = User.new(
                        email=email,
                        password_hash=hash_password(password),
                        role=role,
                        employee_id=emp_id,
                    )
                    await user_dao.create(u)
                    click.echo(f"  added {email} ({role.value})")

            # ── Outlets ────────────────────────────────────────────────────────
            click.echo("\n── Outlets ───────────────────────────────────────────")
            outlet_objects: dict[str, Outlet] = {}
            existing_outlets = {o.name: o for o in await outlet_dao.list_all(include_inactive=True)}

            for outlet_name, outlet_address, outlet_phone in _OUTLETS:
                if outlet_name in existing_outlets:
                    existing = existing_outlets[outlet_name]
                    outlet_objects[outlet_name] = existing
                    if not existing.phone:
                        await outlet_dao.update(existing.id, phone=outlet_phone)
                        click.echo(f"  updated phone {outlet_name}: {outlet_phone}")
                    else:
                        click.echo(f"  skip  {outlet_name}")
                else:
                    o = Outlet.new(name=outlet_name, address=outlet_address, phone=outlet_phone)
                    await outlet_dao.create(o)
                    outlet_objects[outlet_name] = o
                    click.echo(f"  added {outlet_name}")

            # ── Employee → Outlet assignments ──────────────────────────────────
            click.echo("\n── Employee → Outlet Assignments ─────────────────────")
            for email, outlet_names in _OUTLET_EMP_ASSIGNMENTS.items():
                emp = employee_objects.get(email)
                if not emp:
                    continue
                current = set(await emp_dao.list_outlets(emp.id))
                for oname in outlet_names:
                    o = outlet_objects.get(oname)
                    if o and o.id not in current:
                        await emp_dao.assign_outlet(emp.id, o.id)
                        await outlet_dao.assign_employee(o.id, emp.id)
                        click.echo(f"  {emp.name} → {oname}")
                    elif o:
                        click.echo(f"  skip  {emp.name} → {oname}")

            # ── Outlet service overrides ───────────────────────────────────────
            click.echo("\n── Outlet Service Overrides ──────────────────────────")
            for outlet_name, svc_name, is_active in _OUTLET_SERVICE_OVERRIDES:
                o = outlet_objects.get(outlet_name)
                svc = svc_by_name.get(svc_name)
                if not o or not svc:
                    continue
                existing_override = await session.execute(
                    select(OutletServiceORM).where(
                        OutletServiceORM.outlet_id == o.id,
                        OutletServiceORM.service_id == svc.id,
                    )
                )
                row = existing_override.scalar_one_or_none()
                if row is None:
                    session.add(
                        OutletServiceORM(outlet_id=o.id, service_id=svc.id, is_active=is_active)
                    )
                    await session.commit()
                    status = "active" if is_active else "inactive"
                    click.echo(f"  {outlet_name}: {svc_name} → {status}")
                else:
                    click.echo(f"  skip  {outlet_name}: {svc_name}")

            # ── Appointments ───────────────────────────────────────────────────
            click.echo("\n── Appointments ──────────────────────────────────────")
            await _seed_appointments(
                appt_dao=appt_dao,
                session=session,
                employee_objects=employee_objects,
                customer_objects=customer_objects,
                svc_by_name=svc_by_name,
                outlet_objects=outlet_objects,
                today=today,
            )

            # ── Employee Leaves ────────────────────────────────────────────────
            click.echo("\n── Employee Leaves ───────────────────────────────────")
            await _seed_leaves(leave_dao, employee_objects, today)

            # ── Business Closures ──────────────────────────────────────────────
            click.echo("\n── Business Closures ─────────────────────────────────")
            await _seed_closures(closure_dao, outlet_objects, today)

            # ── Customer Notes ─────────────────────────────────────────────────
            click.echo("\n── Customer Notes ────────────────────────────────────")
            await _seed_customer_notes(session, customer_objects)

            # ── Chat History ───────────────────────────────────────────────────
            click.echo("\n── Chat History ──────────────────────────────────────")
            await _seed_chat(
                conv_dao,
                msg_dao,
                appt_dao,
                customer_objects,
                outlet_objects,
                employee_objects,
                svc_by_name,
                today,
            )

            # ── Reply Snippets ─────────────────────────────────────────────────
            click.echo("\n── Reply Snippets ────────────────────────────────────")
            await _seed_reply_snippets(snippet_dao)

            # ── Blast Messages ─────────────────────────────────────────────────
            click.echo("\n── Blast Messages ────────────────────────────────────")
            await _seed_blasts(blast_dao, recip_dao, customer_objects)

            # ── Meta Template Configs ──────────────────────────────────────────
            click.echo("\n── Meta Template Configs ──────────────────────────────")
            await _seed_meta_configs(session)

            click.echo("\n✓ Seed complete.")

    finally:
        await db.close()


async def _seed_appointments(
    appt_dao: AppointmentDAO,
    session,
    employee_objects: dict,
    customer_objects: dict,
    svc_by_name: dict,
    outlet_objects: dict,
    today: date,
) -> None:
    from sqlalchemy import select
    from halo.infrastructure.orm import Appointment as AppointmentORM

    existing = await session.execute(select(AppointmentORM.id))
    if existing.scalars().first():
        click.echo("  skip  appointments already seeded")
        return

    mei = employee_objects["mei.lin@glowspa.com"]
    aisha = employee_objects["aisha.rahman@glowspa.com"]
    priya = employee_objects["priya.nair@glowspa.com"]
    zara = employee_objects["zara.abdullah@glowspa.com"]

    sarah = customer_objects["sarah.tan@email.com"]
    nurul = customer_objects["nurul.huda@email.com"]
    jessica = customer_objects["jessica.lim@email.com"]
    fatimah = customer_objects["fatimah.zahra@email.com"]
    chloe = customer_objects["chloe.wong@email.com"]
    rachel = customer_objects["rachel.ng@email.com"]
    nadia = customer_objects["nadia.aziz@email.com"]
    wei = customer_objects["wei.ling@email.com"]
    sarah_dup = customer_objects.get("sarah.t@gmail.com")
    jess_dup = customer_objects.get("jess.lim@email.com")
    nurul_dup = customer_objects.get("nurul.h@gmail.com")
    chloe_dup = customer_objects.get("chloe.w@hotmail.com")

    classic = svc_by_name["Classic Facial"]
    bright = svc_by_name["Brightening Facial"]
    antiage = svc_by_name["Anti-Aging Facial"]
    hydra = svc_by_name["Hydra Facial"]
    acne = svc_by_name["Acne Clarifying Facial"]
    brow = svc_by_name["Eyebrow Shaping & Tint"]
    lash = svc_by_name["Eyelash Lift & Tint"]
    led = svc_by_name["LED Light Therapy"]

    klcc = outlet_objects.get("Glow Spa KLCC")
    bangsar = outlet_objects.get("Glow Spa Bangsar")
    klcc_id = klcc.id if klcc else None
    bangsar_id = bangsar.id if bangsar else None

    # Helper: find the nearest weekday at or after a given offset from today
    def nearest_weekday(offset_days: int, target_weekday: int) -> date:
        d = today + timedelta(days=offset_days)
        while d.weekday() != target_weekday:
            d += timedelta(days=1)
        return d

    # Past appointments (last 4 weeks) — mix of confirmed and cancelled
    # (date_offset, hour, minute, duration, employee, customer, service, status, outlet_id)
    records: list[tuple[date, int, int, int, object, object, object, str, str | None]] = [
        # Week -4
        (nearest_weekday(-28, 1), 10, 0, 60, mei, sarah, classic, "confirmed", klcc_id),
        (nearest_weekday(-28, 3), 14, 0, 75, aisha, nurul, bright, "confirmed", klcc_id),
        (nearest_weekday(-28, 4), 11, 0, 90, zara, chloe, hydra, "confirmed", bangsar_id),
        (nearest_weekday(-27, 2), 13, 0, 45, priya, jessica, lash, "confirmed", klcc_id),
        # Week -3
        (nearest_weekday(-21, 1), 10, 0, 60, mei, sarah, classic, "confirmed", klcc_id),
        (nearest_weekday(-21, 3), 15, 0, 75, aisha, fatimah, acne, "cancelled", klcc_id),
        (nearest_weekday(-21, 5), 11, 0, 30, priya, wei, brow, "confirmed", klcc_id),
        (nearest_weekday(-20, 4), 16, 0, 30, zara, nadia, led, "confirmed", bangsar_id),
        # Week -2
        (nearest_weekday(-14, 0), 9, 30, 60, mei, rachel, classic, "confirmed", klcc_id),
        (nearest_weekday(-14, 2), 14, 0, 60, aisha, sarah, bright, "confirmed", klcc_id),
        (nearest_weekday(-14, 4), 11, 0, 90, zara, chloe, hydra, "confirmed", bangsar_id),
        (nearest_weekday(-14, 3), 13, 30, 45, priya, wei, lash, "confirmed", klcc_id),
        (nearest_weekday(-13, 5), 10, 0, 75, aisha, nurul, bright, "cancelled", klcc_id),
        # Week -1
        (nearest_weekday(-7, 1), 10, 0, 75, mei, nurul, antiage, "confirmed", klcc_id),
        (nearest_weekday(-7, 2), 14, 0, 60, aisha, jessica, classic, "confirmed", klcc_id),
        (nearest_weekday(-7, 4), 11, 0, 30, priya, wei, brow, "confirmed", klcc_id),
        (nearest_weekday(-7, 5), 15, 0, 30, zara, nadia, led, "confirmed", bangsar_id),
        (nearest_weekday(-6, 6), 10, 0, 45, zara, rachel, lash, "confirmed", bangsar_id),
        # This week (before today)
        (
            today - timedelta(days=1) if today.weekday() > 0 else today - timedelta(days=2),
            10,
            0,
            60,
            mei,
            sarah,
            classic,
            "confirmed",
            klcc_id,
        ),
    ]

    # Past appointments for duplicate-identity customers (simulating separate booking channels)
    dup_records: list[tuple[date, int, int, int, object, object, object, str, str | None]] = []
    if sarah_dup:
        dup_records.append(
            (nearest_weekday(-14, 2), 16, 0, 60, aisha, sarah_dup, bright, "confirmed", klcc_id)
        )
    if jess_dup:
        dup_records.append(
            (nearest_weekday(-7, 3), 11, 0, 30, priya, jess_dup, brow, "confirmed", klcc_id)
        )
    if nurul_dup:
        dup_records.append(
            (nearest_weekday(-21, 4), 14, 0, 75, aisha, nurul_dup, bright, "confirmed", klcc_id)
        )
    if chloe_dup:
        dup_records.append(
            (nearest_weekday(-14, 5), 10, 0, 90, zara, chloe_dup, hydra, "confirmed", bangsar_id)
        )

    # Upcoming appointments (next 2 weeks)
    upcoming: list[tuple[date, int, int, int, object, object, object, str, str | None]] = [
        # This week (after today)
        (nearest_weekday(1, 1), 10, 0, 75, mei, nurul, antiage, "confirmed", klcc_id),
        (nearest_weekday(1, 2), 14, 30, 60, aisha, fatimah, acne, "confirmed", klcc_id),
        (nearest_weekday(1, 3), 11, 0, 30, priya, wei, brow, "confirmed", klcc_id),
        (nearest_weekday(1, 4), 15, 0, 90, zara, chloe, hydra, "confirmed", bangsar_id),
        (nearest_weekday(1, 5), 10, 0, 60, aisha, rachel, classic, "confirmed", klcc_id),
        # Next week
        (nearest_weekday(7, 0), 9, 30, 60, mei, jessica, classic, "confirmed", klcc_id),
        (nearest_weekday(7, 1), 11, 0, 75, mei, sarah, antiage, "confirmed", klcc_id),
        (nearest_weekday(7, 2), 14, 0, 60, aisha, nurul, bright, "confirmed", klcc_id),
        (nearest_weekday(7, 3), 10, 0, 45, priya, rachel, lash, "confirmed", klcc_id),
        (nearest_weekday(7, 4), 13, 0, 30, zara, nadia, led, "confirmed", bangsar_id),
        (nearest_weekday(7, 5), 10, 0, 90, zara, chloe, hydra, "confirmed", bangsar_id),
        # Week after next
        (nearest_weekday(14, 1), 10, 0, 60, mei, rachel, classic, "confirmed", klcc_id),
        (nearest_weekday(14, 3), 15, 0, 75, aisha, fatimah, acne, "confirmed", klcc_id),
        (nearest_weekday(14, 5), 11, 0, 30, priya, wei, brow, "confirmed", klcc_id),
    ]

    all_appts = records + dup_records + upcoming
    count = 0
    for appt_date, hour, minute, duration, emp, cust, svc, status, outlet_id in all_appts:
        start = _dt(appt_date, hour, minute)
        end = start + timedelta(minutes=duration)
        appt = Appointment.new(
            title=f"{svc.name}",
            start_time=start,
            end_time=end,
            employee_id=emp.id,
            customer_id=cust.id,
            service_id=svc.id,
            outlet_id=outlet_id,
        )
        appt.status = AppointmentStatus(status)
        await appt_dao.create(appt)
        count += 1

    click.echo(f"  added {count} appointments ({len(records)} past, {len(upcoming)} upcoming)")


async def _seed_leaves(
    leave_dao: EmployeeLeaveDAO,
    employee_objects: dict,
    today: date,
) -> None:
    from sqlalchemy.exc import IntegrityError

    priya = employee_objects["priya.nair@glowspa.com"]
    zara = employee_objects["zara.abdullah@glowspa.com"]
    mei = employee_objects["mei.lin@glowspa.com"]

    leaves: list[tuple[object, date, date, LeaveType, str | None]] = [
        # Priya: upcoming annual leave (next week Mon–Wed)
        (
            priya,
            today + timedelta(days=7),
            today + timedelta(days=9),
            LeaveType.ANNUAL_LEAVE,
            "Raya holiday",
        ),
        # Zara: sick leave last week
        (zara, today - timedelta(days=5), today - timedelta(days=4), LeaveType.SICK_LEAVE, None),
        # Mei: upcoming one-day emergency leave
        (
            mei,
            today + timedelta(days=3),
            today + timedelta(days=3),
            LeaveType.EMERGENCY_LEAVE,
            "Family matter",
        ),
    ]

    for emp, from_d, to_d, lt, notes in leaves:
        existing = await leave_dao.list_by_employee(emp.id)
        already = any(lv.from_date == from_d for lv in existing)
        if already:
            click.echo(f"  skip  {emp.name} leave {from_d}")
        else:
            try:
                leave = EmployeeLeave.new(
                    employee_id=emp.id,
                    from_date=from_d,
                    to_date=to_d,
                    leave_type=lt,
                    notes=notes,
                )
                await leave_dao.create(leave)
                click.echo(f"  added {emp.name}: {lt.value} {from_d} → {to_d}")
            except (ValueError, IntegrityError) as e:
                click.echo(f"  skip  {emp.name} leave (overlap — {e!r})")


async def _seed_closures(
    closure_dao: BusinessClosureDAO,
    outlet_objects: dict,
    today: date,
) -> None:
    klcc = outlet_objects.get("Glow Spa KLCC")
    bangsar = outlet_objects.get("Glow Spa Bangsar")

    # (outlet, from_date, to_date, name, closure_type)
    # We store full-day closures as 00:00 → 23:59 UTC
    closure_specs: list[tuple[object, date, date, str, ClosureType]] = []

    # Coming Hari Raya Haji (approximate — next month)
    raya = today.replace(day=1) + timedelta(days=35)
    raya = raya.replace(day=6)  # ~June 6
    if klcc:
        closure_specs.append((klcc, raya, raya, "Hari Raya Haji", ClosureType.PUBLIC_HOLIDAY))
    if bangsar:
        closure_specs.append((bangsar, raya, raya, "Hari Raya Haji", ClosureType.PUBLIC_HOLIDAY))

    # KLCC: 3-day renovation next month
    reno_start = today + timedelta(days=21)
    reno_end = today + timedelta(days=23)
    if klcc:
        closure_specs.append(
            (klcc, reno_start, reno_end, "Outlet Renovation", ClosureType.PLANNED_CLOSURE)
        )

    for outlet, from_d, to_d, name, ctype in closure_specs:
        if outlet is None:
            continue
        existing = await closure_dao.list_by_range(outlet.id, from_d, to_d)
        if any(c.name == name for c in existing):
            click.echo(f"  skip  {outlet.name}: {name}")
        else:
            from_dt = datetime(from_d.year, from_d.month, from_d.day, 0, 0, tzinfo=UTC)
            to_dt = datetime(to_d.year, to_d.month, to_d.day, 23, 59, tzinfo=UTC)
            closure = BusinessClosure.new(
                outlet_id=outlet.id,
                from_datetime=from_dt,
                to_datetime=to_dt,
                name=name,
                closure_type=ctype,
            )
            await closure_dao.create(closure)
            click.echo(f"  added {outlet.name}: {name} ({from_d} → {to_d})")


async def _seed_customer_notes(session, customer_objects: dict) -> None:
    from sqlalchemy import select
    from halo.infrastructure.orm import CustomerNote as CustomerNoteORM
    from halo.domain.customers.dao import CustomerNoteDAO
    from halo.domain.customers.models import CustomerNote

    note_dao = CustomerNoteDAO(session)

    notes: list[tuple[str, str]] = [
        (
            "sarah.tan@email.com",
            "Prefers Aisha for facials — great rapport. Sensitive to benzoyl peroxide.",
        ),
        (
            "sarah.tan@email.com",
            "Has tried the Brightening Facial twice, loves the result. Considering Anti-Aging next visit.",
        ),
        ("nurul.huda@email.com", "Usually books 4–6 PM slots. Commutes from Petaling Jaya."),
        (
            "fatimah.zahra@email.com",
            "Dermatologist confirmed retinol + BHA is OK with 3-day gap. Cleared for Acne Facial.",
        ),
        (
            "chloe.wong@email.com",
            "VIP — visits every 4 weeks without fail. Considering loyalty tier upgrade.",
        ),
        (
            "rachel.ng@email.com",
            "Referred by Sarah Tan. Interested in a skin consultation before first facial.",
        ),
        (
            "wei.ling@email.com",
            "LED + brow combo is her signature treatment. Books every 3 weeks on Friday mornings.",
        ),
        ("sarah.t@gmail.com", "Booked via WhatsApp. Same person as Sarah Tan?"),
        ("nurul.h@gmail.com", "Booked via WhatsApp. Same person as Nurul Huda?"),
        ("jess.lim@email.com", "Walk-in customer, similar name to Jessica Lim."),
    ]

    for email, content in notes:
        cust = customer_objects.get(email)
        if not cust:
            continue
        existing = await session.execute(
            select(CustomerNoteORM).where(
                CustomerNoteORM.customer_id == cust.id,
                CustomerNoteORM.content == content,
            )
        )
        if existing.scalar_one_or_none():
            continue
        note = CustomerNote.new(customer_id=cust.id, author_id=None, content=content)
        await note_dao.create(note)

    click.echo(f"  added notes for {len({e for e, _ in notes})} customers")


async def _seed_chat(
    conv_dao: ConversationDAO,
    msg_dao: MessageDAO,
    appt_dao: AppointmentDAO,
    customer_objects: dict,
    outlet_objects: dict,
    employee_objects: dict,
    svc_by_name: dict,
    today: date,
) -> None:
    sarah = customer_objects.get("sarah.tan@email.com")
    nurul = customer_objects.get("nurul.huda@email.com")
    fatimah = customer_objects.get("fatimah.zahra@email.com")
    jessica = customer_objects.get("jessica.lim@email.com")
    nadia = customer_objects.get("nadia.aziz@email.com")

    klcc_id = outlet_objects.get("Glow Spa KLCC", type("", (), {"id": None})()).id
    bangsar_id = outlet_objects.get("Glow Spa Bangsar", type("", (), {"id": None})()).id

    mei = employee_objects.get("mei.lin@glowspa.com")
    zara = employee_objects.get("zara.abdullah@glowspa.com")
    classic = svc_by_name.get("Classic Facial")
    hydra = svc_by_name.get("Hydra Facial")

    # Pending appointments for active chat sessions — find the next available weekday
    def next_weekday(n: int) -> date:
        d = today + timedelta(days=1)
        count = 0
        while True:
            if d.weekday() < 5:  # Mon–Fri
                count += 1
                if count == n:
                    return d
            d += timedelta(days=1)

    # Jessica: Classic Facial with Mei Lin, next Wednesday at 10:00
    jessica_appt_date = next_weekday(3)  # ~3 business days out
    jessica_appt_start = _dt(jessica_appt_date, 10, 0)
    jessica_appt_end = jessica_appt_start + timedelta(minutes=60)
    jessica_appt_time_str = jessica_appt_start.strftime("%A, %-d %b at %-I:%M %p")

    # Nadia: Hydra Facial with Zara, day after Jessica's slot
    nadia_appt_date = next_weekday(4)  # ~4 business days out
    nadia_appt_start = _dt(nadia_appt_date, 15, 0)
    nadia_appt_end = nadia_appt_start + timedelta(minutes=90)
    nadia_appt_time_str = nadia_appt_start.strftime("%A, %-d %b at %-I:%M %p")

    async def _make_conv(
        customer,
        status: ConversationStatus,
        platform: Platform,
        messages: list[tuple[MessageRole, str]],
        outlet_id: str | None = None,
        summary: str | None = None,
    ) -> Conversation | None:
        if customer is None:
            return None
        existing = await conv_dao.list_by_customer(customer.id)
        # Only skip if a conversation with matching status already exists
        if any(c.status == status for c in existing):
            click.echo(f"  skip  {status.value} conv for {customer.name}")
            return None
        conv = Conversation.new(customer_id=customer.id, platform=platform, outlet_id=outlet_id)
        conv.status = status
        if summary:
            conv.handover_summary = summary
        await conv_dao.create(conv)
        for role, content in messages:
            await msg_dao.create(Message.new(conv.id, role, content))
        click.echo(f"  added {status.value} conv for {customer.name}")
        return conv

    # ── Sarah: resolved booking conversation at KLCC ──────────────────────────
    await _make_conv(
        sarah,
        ConversationStatus.RESOLVED,
        Platform.WEB,
        outlet_id=klcc_id,
        messages=[
            (MessageRole.CUSTOMER, "Hi! I'd like to book a Classic Facial for this Saturday."),
            (
                MessageRole.ASSISTANT,
                "Of course! Aisha and Priya are both available at KLCC on Saturday. Aisha has a slot at 10:00 and Priya at 11:00. Which works for you?",
            ),
            (MessageRole.CUSTOMER, "Aisha at 10:00 please!"),
            (
                MessageRole.ASSISTANT,
                "Done! Classic Facial with Aisha Rahman on Saturday at 10:00 AM at Glow Spa KLCC. See you then! 😊",
            ),
        ],
    )

    # ── Nurul: resolved rescheduling conversation ─────────────────────────────
    await _make_conv(
        nurul,
        ConversationStatus.RESOLVED,
        Platform.WHATSAPP,
        outlet_id=klcc_id,
        messages=[
            (MessageRole.CUSTOMER, "Hi, can I move my Tuesday appointment to Thursday afternoon?"),
            (
                MessageRole.ASSISTANT,
                "Sure! Your Brightening Facial on Tuesday at 2 PM can be moved to Thursday. Aisha is free at 3 PM or 4 PM — which do you prefer?",
            ),
            (MessageRole.CUSTOMER, "4 PM Thursday please."),
            (
                MessageRole.ASSISTANT,
                "Done! Your Brightening Facial is now on Thursday at 4:00 PM with Aisha Rahman. See you then!",
            ),
        ],
    )

    # ── Fatimah: pending_human — medical question ─────────────────────────────
    await _make_conv(
        fatimah,
        ConversationStatus.PENDING_HUMAN,
        Platform.WEB,
        outlet_id=klcc_id,
        summary="Customer wants to confirm salicylic acid peel is safe to combine with prescribed retinol before booking the Acne Clarifying Facial.",
        messages=[
            (MessageRole.CUSTOMER, "Hi, I want to book the Acne Clarifying Facial."),
            (
                MessageRole.ASSISTANT,
                "Happy to help! The Acne Clarifying Facial uses a salicylic acid peel. Are you currently using any prescription skin treatments?",
            ),
            (
                MessageRole.CUSTOMER,
                "Yes, I'm on retinol prescribed by my dermatologist. Is that okay?",
            ),
            (
                MessageRole.ASSISTANT,
                "Great question — combining retinol with a salicylic acid peel can sometimes cause increased sensitivity. I'd like to connect you with one of our therapists to discuss this before we book. Is that okay?",
            ),
            (MessageRole.CUSTOMER, "Yes please, I'd like to speak to someone."),
            (
                MessageRole.ASSISTANT,
                "Connecting you with a team member now. They'll be with you shortly.",
            ),
        ],
    )

    # ── Jessica: active conversation — booked pending confirmation ────────────
    # Create a pending_confirmation appointment for Jessica, then seed the chat
    # that references it so the outlet admin sees it in the pending confirmations banner
    jessica_existing_appt = None
    if jessica and classic and mei and klcc_id:
        from sqlalchemy import select as sa_select
        from halo.infrastructure.orm import Appointment as AppointmentORM

        result = await appt_dao.session.execute(
            sa_select(AppointmentORM).where(
                AppointmentORM.customer_id == jessica.id,
                AppointmentORM.status == "pending_confirmation",
            )
        )
        jessica_existing_appt = result.scalar_one_or_none()
        if jessica_existing_appt is None:
            appt = Appointment.new(
                title=classic.name,
                start_time=jessica_appt_start,
                end_time=jessica_appt_end,
                employee_id=mei.id,
                customer_id=jessica.id,
                service_id=classic.id,
                outlet_id=klcc_id,
            )
            appt.status = AppointmentStatus.PENDING_CONFIRMATION
            await appt_dao.create(appt)
            jessica_existing_appt = appt
            click.echo(
                f"  added pending_confirmation appointment for Jessica ({jessica_appt_time_str})"
            )
        else:
            click.echo("  skip  Jessica pending appointment already exists")

    await _make_conv(
        jessica,
        ConversationStatus.ACTIVE,
        Platform.WEB,
        outlet_id=klcc_id,
        messages=[
            (MessageRole.CUSTOMER, "What services do you offer for sensitive skin?"),
            (
                MessageRole.ASSISTANT,
                "For sensitive skin, we recommend our Classic Facial or the Brightening Facial — both are gentle and use non-irritating formulations. We also offer LED Light Therapy which is completely non-invasive. Would you like to book one of these?",
            ),
            (
                MessageRole.CUSTOMER,
                "I think the Classic Facial sounds good. What's the next available slot?",
            ),
            (
                MessageRole.ASSISTANT,
                f"For the Classic Facial, Mei Lin has availability {jessica_appt_time_str} at KLCC. I've placed a booking request for that slot — our team will confirm it shortly. Is there anything else I can help with?",
            ),
        ],
    )

    # ── Nadia: active conversation — booked pending confirmation at Bangsar ───
    nadia_existing_appt = None
    if nadia and hydra and zara and bangsar_id:
        from sqlalchemy import select as sa_select
        from halo.infrastructure.orm import Appointment as AppointmentORM

        result = await appt_dao.session.execute(
            sa_select(AppointmentORM).where(
                AppointmentORM.customer_id == nadia.id,
                AppointmentORM.status == "pending_confirmation",
            )
        )
        nadia_existing_appt = result.scalar_one_or_none()
        if nadia_existing_appt is None:
            appt = Appointment.new(
                title=hydra.name,
                start_time=nadia_appt_start,
                end_time=nadia_appt_end,
                employee_id=zara.id,
                customer_id=nadia.id,
                service_id=hydra.id,
                outlet_id=bangsar_id,
            )
            appt.status = AppointmentStatus.PENDING_CONFIRMATION
            await appt_dao.create(appt)
            nadia_existing_appt = appt
            click.echo(
                f"  added pending_confirmation appointment for Nadia ({nadia_appt_time_str})"
            )
        else:
            click.echo("  skip  Nadia pending appointment already exists")

    await _make_conv(
        nadia,
        ConversationStatus.ACTIVE,
        Platform.MESSENGER,
        outlet_id=bangsar_id,
        messages=[
            (MessageRole.CUSTOMER, "Hi! I want to book at the Bangsar branch."),
            (
                MessageRole.ASSISTANT,
                "I see you're enquiring about our Glow Spa Bangsar branch — I'll route you to their team. At Bangsar we have Sophie and Zara available. What service are you interested in?",
            ),
            (MessageRole.CUSTOMER, "I'd like the Hydra Facial."),
            (
                MessageRole.ASSISTANT,
                f"Great choice! Zara specialises in the Hydra Facial at our Bangsar outlet. I've placed a booking request for {nadia_appt_time_str} with Zara — our team will confirm it shortly. Let us know if you'd like a different time!",
            ),
        ],
    )

    # ── Duplicate-identity conversations ──────────────────────────────────────
    sarah_dup = customer_objects.get("sarah.t@gmail.com")
    nurul_dup = customer_objects.get("nurul.h@gmail.com")

    await _make_conv(
        sarah_dup,
        ConversationStatus.RESOLVED,
        Platform.WHATSAPP,
        outlet_id=klcc_id,
        messages=[
            (
                MessageRole.CUSTOMER,
                "Hi, I booked a facial last time. Can I get the brightening one again?",
            ),
            (
                MessageRole.ASSISTANT,
                "Of course! I see you've had the Brightening Facial before. Aisha has a slot this Thursday at 4 PM at KLCC. Shall I book it?",
            ),
            (MessageRole.CUSTOMER, "Yes please!"),
            (
                MessageRole.ASSISTANT,
                "Done! Brightening Facial with Aisha Rahman on Thursday at 4:00 PM at Glow Spa KLCC. See you then!",
            ),
        ],
    )

    await _make_conv(
        nurul_dup,
        ConversationStatus.RESOLVED,
        Platform.WHATSAPP,
        outlet_id=klcc_id,
        messages=[
            (MessageRole.CUSTOMER, "Hey, want to book a facial for next week."),
            (
                MessageRole.ASSISTANT,
                "Sure! We have Brightening and Anti-Aging facials available. Which would you prefer?",
            ),
            (MessageRole.CUSTOMER, "Brightening please, afternoon if possible."),
            (
                MessageRole.ASSISTANT,
                "Aisha has a Brightening Facial slot on Thursday at 2 PM at KLCC. I'll book that for you!",
            ),
        ],
    )


async def _seed_meta_configs(session) -> None:
    from halo.domain.templates.dao import MetaTemplateConfigDAO

    meta_dao = MetaTemplateConfigDAO(session)
    for event_type in [
        "booking_confirmation",
        "booking_cancellation",
        "appointment_updated",
        "appointment_reminder",
        "re_engagement",
    ]:
        existing = await meta_dao.get_by_event_type(event_type)
        if existing:
            click.echo(f"  skip  {event_type}")
            continue
        template_name = event_type
        language_code = "en_US"
        if settings.meta:
            template_name = getattr(settings.meta, f"template_{event_type}", None) or event_type
            language_code = settings.meta.template_language_code
        await meta_dao.upsert(
            event_type=event_type, template_name=template_name, language_code=language_code
        )
        click.echo(f"  added {event_type}")


async def _seed_reply_snippets(snippet_dao: ReplySnippetDAO) -> None:
    existing = await snippet_dao.list_filtered(is_active=None)
    existing_titles = {s.title for s in existing}
    added = 0
    for title, category, locale, content in _REPLY_SNIPPETS:
        if title in existing_titles:
            continue
        snippet = ReplySnippet.new(
            title=title,
            category=category,
            content=content,
            locale=locale,
        )
        await snippet_dao.create(snippet)
        added += 1
    click.echo(f"  added {added} snippets ({len(existing_titles)} already existed)")


async def _seed_blasts(
    blast_dao: BlastDAO,
    recip_dao: BlastRecipientDAO,
    customer_objects: dict,
) -> None:
    from datetime import datetime, timedelta, UTC

    existing = await blast_dao.list_all(limit=100)
    existing_titles = set()
    for b in existing:
        # Use message_body prefix as dedup key (no title field on Blast model)
        if b.message_body:
            existing_titles.add(b.message_body[:40])

    # Stagger created_at so blasts appear in a sensible order in the history tab
    base_time = datetime.now(UTC) - timedelta(days=30)
    added = 0

    for i, spec in enumerate(_BLASTS):
        body_prefix = (spec["message_body"] or "")[:40]
        if body_prefix in existing_titles:
            click.echo(f"  skip  {spec['title']}")
            continue

        recipient_emails: list[tuple[str, RecipientStatus, DeliveryStatus | None]] = spec[
            "recipients"
        ]
        recipient_count = len(recipient_emails)

        # Compute counts from recipient statuses
        sent_count = sum(1 for _, s, _ in recipient_emails if s == RecipientStatus.SENT)
        failed_count = sum(1 for _, s, _ in recipient_emails if s == RecipientStatus.FAILED)
        skipped_count = sum(1 for _, s, _ in recipient_emails if s == RecipientStatus.SKIPPED)

        blast = Blast.new(
            platform=spec["platform"],
            message_type=spec["message_type"],
            message_body=spec["message_body"],
            filter_criteria=spec.get("filter_criteria"),
            status=spec["status"],
            recipient_count=recipient_count,
        )
        # Set realistic counts on completed blasts
        blast.sent_count = sent_count
        blast.failed_count = failed_count
        blast.skipped_count = skipped_count
        # Stagger created_at
        blast.created_at = base_time + timedelta(days=i * 7)
        blast.updated_at = blast.created_at + timedelta(hours=1)

        await blast_dao.create(blast)

        # Seed recipients
        recipients: list[BlastRecipient] = []
        for email, r_status, d_status in recipient_emails:
            cust = customer_objects.get(email)
            if not cust:
                continue
            recip = BlastRecipient.new(
                blast_id=blast.id,
                customer_id=cust.id,
                source=RecipientSource.FILTER,
                status=r_status,
            )
            if r_status == RecipientStatus.SENT:
                recip.sent_at = blast.created_at + timedelta(minutes=5)
                recip.delivery_status = d_status
                if d_status in (DeliveryStatus.DELIVERED, DeliveryStatus.READ):
                    recip.delivered_at = blast.created_at + timedelta(minutes=10)
                if d_status == DeliveryStatus.READ:
                    recip.read_at = blast.created_at + timedelta(minutes=30)
            elif r_status == RecipientStatus.FAILED:
                recip.error = "Message delivery failed — invalid number"
            recipients.append(recip)

        if recipients:
            await recip_dao.bulk_create(recipients)

        click.echo(
            f"  added [{spec['status'].value}] {spec['title']} ({recipient_count} recipients)"
        )
        added += 1

    if added == 0:
        click.echo("  all blasts already seeded")


async def _seed_customer_links(
    session,
    customer_objects: dict[str, Customer],
) -> None:
    """Seed linked customers and merge suggestions for testing the identity linking feature."""
    from sqlalchemy import select
    from halo.infrastructure.orm import Customer as CustomerORM
    from halo.infrastructure.orm import CustomerLink as CustomerLinkORM

    link_dao = CustomerLinkDAO(session)

    sarah = customer_objects.get("sarah.tan@email.com")
    chloe = customer_objects.get("chloe.wong@email.com")
    jessica = customer_objects.get("jessica.lim@email.com")
    nadia = customer_objects.get("nadia.aziz@email.com")
    nurul = customer_objects.get("nurul.huda@email.com")
    fatimah = customer_objects.get("fatimah.zahra@email.com")
    sarah_dup = customer_objects.get("sarah.t@gmail.com")
    jess_dup = customer_objects.get("jess.lim@email.com")
    nurul_dup = customer_objects.get("nurul.h@gmail.com")
    chloe_dup = customer_objects.get("chloe.w@hotmail.com")

    # --- Set platform IDs to simulate multi-channel customers ---
    platform_updates = [
        (sarah, "whatsapp_id", "whatsapp:60187654321"),
        (sarah, "instagram_id", "instagram:sarah_tan_kl"),
        (chloe, "messenger_id", "messenger:chloe.wong.profile"),
        (chloe, "instagram_id", "instagram:chloe_wong_my"),
        (jessica, "instagram_id", "instagram:jessica_lim_kl"),
        (nadia, "whatsapp_id", "whatsapp:60187654327"),
        (nurul, "whatsapp_id", "whatsapp:60187654322"),
        (fatimah, "whatsapp_id", "whatsapp:60187654324"),
        (sarah_dup, "whatsapp_id", "whatsapp:60187654321"),
        (jess_dup, "instagram_id", "instagram:jess_lim_kl"),
        (nurul_dup, "whatsapp_id", "whatsapp:60187654322"),
        (chloe_dup, "messenger_id", "messenger:chloe.w.hotmail"),
    ]

    for cust, attr, val in platform_updates:
        if cust is None:
            continue
        result = await session.execute(select(CustomerORM).where(CustomerORM.id == cust.id))
        row = result.scalar_one_or_none()
        if row and getattr(row, attr) != val:
            setattr(row, attr, val)
            await session.flush()
            click.echo(f"  set {attr}={val} on {cust.name}")

    await session.commit()

    # --- Link customers (pre-existing links for testing) ---
    #   Jessica (primary) ← Chloe (alias)    — multi-channel identity
    #   Sarah   (primary) ← Nadia  (alias)   — separate scenario
    link_pairs: list[tuple[Customer | None, Customer | None]] = [
        (jessica, chloe),
        (sarah, nadia),
    ]

    for primary, alias in link_pairs:
        if primary is None or alias is None:
            continue
        fresh = await session.execute(select(CustomerLinkORM.linked_customer_id))
        current = {row[0] for row in fresh.all()}
        if alias.id in current or primary.id in current:
            continue
        await link_dao.link(primary.id, alias.id, None)
        await session.commit()
        click.echo(f"  linked {alias.name} → {primary.name} (primary)")

    # --- Flag merge suggestions (unlinked suspected duplicates) ---
    #   These pairs are NOT linked yet — they appear as suggestions for admin review.
    #   Each pair shares a phone number or has very similar names.
    suggestion_pairs: list[tuple[Customer | None, Customer | None, str]] = [
        (nurul, fatimah, "manual"),
        (jessica, jess_dup, "same-phone"),
        (nurul, nurul_dup, "same-phone"),
        (sarah, sarah_dup, "same-phone"),
        (chloe, chloe_dup, "same-phone"),
    ]

    suggestion_dao = MergeSuggestionDAO(session)
    for cust_a, cust_b, source in suggestion_pairs:
        if cust_a is None or cust_b is None:
            continue
        added = await suggestion_dao.add(cust_a.id, cust_b.id, source)
        if added:
            await session.commit()
            click.echo(f"  flagged {cust_a.name} ↔ {cust_b.name} [{source}]")
