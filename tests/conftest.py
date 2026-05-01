from __future__ import annotations

import os

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.infrastructure.database import Database
from booking_agent.domain.appointments.dao import AppointmentDAO
from booking_agent.domain.availability.dao import AvailabilityRuleDAO
from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.customers.dao import CustomerDAO
from booking_agent.domain.services.dao import ServiceDAO
from booking_agent.domain.appointments.service import AppointmentService
from booking_agent.domain.availability.service import AvailabilityService
from booking_agent.domain.employees.service import EmployeeService
from booking_agent.domain.customers.service import CustomerService
from booking_agent.domain.services.service import ServiceService
from booking_agent.domain.smart_booking.service import SmartBookingService
from booking_agent.domain.chat.dao import ConversationDAO, MessageDAO
from booking_agent.domain.chat.service import ChatService
from booking_agent.domain.auth.dao import UserDAO
from booking_agent.domain.auth.service import AuthService

_DEFAULT_TEST_DSN = "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"


def pytest_configure(config: pytest.Config) -> None:
    """Ensure TEST_PG_DSN is set before any test module is imported."""
    if "TEST_PG_DSN" not in os.environ:
        os.environ["TEST_PG_DSN"] = _DEFAULT_TEST_DSN


def _get_test_dsn() -> str:
    return os.environ["TEST_PG_DSN"]


TEST_DSN = _get_test_dsn()

_ALL_TABLES = (
    "appointments, availability_rule_services, availability_rules, "
    "availability_overrides, employee_schedules, employee_schedule_services, "
    "customer_ai_insights, customer_notes, employee_services, "
    "employees, customers, services, conversations, messages, "
    "token_blacklist, users, "
    "meta_template_configs, reply_snippets, "
    "blasts, blast_recipients, blast_opt_outs, "
    "outlets, employee_outlets, outlet_services, business_closures, employee_leaves"
)


@pytest_asyncio.fixture
async def db():
    """Per-test database with NullPool — truncates all tables before each test."""
    database = Database(TEST_DSN)
    database.connect(use_null_pool=True)
    async with database.engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {_ALL_TABLES} RESTART IDENTITY CASCADE"))
    yield database
    await database.close()


@pytest_asyncio.fixture
async def session(db: Database):
    s = db.session()
    try:
        yield s
    finally:
        await s.close()


@pytest_asyncio.fixture
async def appt_dao(session: AsyncSession):
    return AppointmentDAO(session=session)


@pytest_asyncio.fixture
async def rule_dao(session: AsyncSession):
    return AvailabilityRuleDAO(session=session)


@pytest_asyncio.fixture
async def employee_dao(session: AsyncSession):
    return EmployeeDAO(session=session)


@pytest_asyncio.fixture
async def customer_dao(session: AsyncSession):
    return CustomerDAO(session=session)


@pytest_asyncio.fixture
async def service_dao(session: AsyncSession):
    return ServiceDAO(session=session)


@pytest_asyncio.fixture
async def booking_svc(session: AsyncSession):
    return AppointmentService(session=session)


@pytest_asyncio.fixture
async def avail_svc(session: AsyncSession):
    return AvailabilityService(session=session)


@pytest_asyncio.fixture
async def employee_svc(session: AsyncSession):
    return EmployeeService(session=session)


@pytest_asyncio.fixture
async def customer_svc(session: AsyncSession):
    return CustomerService(session=session)


@pytest_asyncio.fixture
async def service_svc(session: AsyncSession):
    return ServiceService(session=session)


@pytest_asyncio.fixture
async def smart_booking_svc(session: AsyncSession):
    return SmartBookingService(session=session)


@pytest_asyncio.fixture
async def conv_dao(session: AsyncSession):
    return ConversationDAO(session=session)


@pytest_asyncio.fixture
async def msg_dao(session: AsyncSession):
    return MessageDAO(session=session)


@pytest_asyncio.fixture
async def chat_svc(session: AsyncSession):
    return ChatService(session=session)


@pytest_asyncio.fixture
async def user_dao(session: AsyncSession):
    return UserDAO(session=session)


@pytest_asyncio.fixture
async def auth_svc(session: AsyncSession):
    return AuthService(session=session)
