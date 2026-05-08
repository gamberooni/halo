from __future__ import annotations

import os

import httpx
import pytest_asyncio
from sqlalchemy import text
from httpx import ASGITransport

from halo.api.app import create_app
from halo.domain.auth.models import User, UserRole
from halo.domain.auth.service import hash_password
from halo.domain.chat.models import (
    Conversation,
    ConversationStatus,
    MessageRole,
)
from halo.domain.chat.dao import ConversationDAO
from halo.domain.chat.service import ChatService
from halo.domain.customers.models import Customer
from halo.domain.customers.dao import CustomerDAO
from halo.infrastructure.database import Database

TEST_DSN = os.getenv(
    "TEST_PG_DSN", "postgresql+asyncpg://booking:booking@localhost:5433/booking_test"
)

ALL_TABLES = (
    "appointments, availability_rule_services, availability_rules, "
    "availability_overrides, employee_schedules, employee_schedule_services, "
    "merge_suggestions, customer_links, customer_ai_insights, customer_notes, employee_services, "
    "employees, customers, services, conversations, messages, "
    "token_blacklist, users, "
    "meta_template_configs, reply_snippets, "
    "blasts, blast_recipients, blast_opt_outs, "
    "outlets, employee_outlets, outlet_services, business_closures, employee_leaves"
)


@pytest_asyncio.fixture
async def client():
    db = Database(TEST_DSN)
    db.connect()
    async with db.engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {ALL_TABLES} RESTART IDENTITY CASCADE"))

    import halo.api.deps as deps

    deps._db = db

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as c:
        yield c

    deps._db = None
    await db.close()


async def _create_customer(db: Database) -> Customer:
    async with db.session() as session:
        dao = CustomerDAO(session=session)
        customer = Customer.new(name="Test Customer", email="test@example.com")
        return await dao.create(customer)


async def _create_user(db: Database) -> tuple[User, str]:
    async with db.session() as session:
        from halo.domain.auth.dao import UserDAO

        dao = UserDAO(session=session)
        hashed = hash_password("secret123")
        user = User.new(email="staff@example.com", password_hash=hashed, role=UserRole.STAFF)
        created = await dao.create(user)
        return created, hashed


class TestCreateConversation:
    async def test_create_conversation(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        customer = await _create_customer(db)
        await db.close()

        resp = await client.post(
            "/chat/conversations",
            json={
                "customer_id": customer.id,
                "name": "Test Customer",
                "email": "test@example.com",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["customer_id"] == customer.id
        assert body["status"] == "active"


class TestGetMessages:
    async def test_get_messages_empty(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        customer = await _create_customer(db)
        user, _ = await _create_user(db)

        async with db.session() as session:
            dao = ConversationDAO(session=session)
            conv = Conversation.new(customer_id=customer.id)
            await dao.create(conv)

            from halo.domain.auth.service import AuthService

            auth_svc = AuthService(session=session)
            token = auth_svc.create_access_token(user)
        await db.close()

        resp = await client.get(
            f"/chat/conversations/{conv.id}/messages",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json() == []


class TestStaffMessage:
    async def test_staff_message_404(self, client: httpx.AsyncClient):
        db = Database(TEST_DSN)
        db.connect()
        user, _ = await _create_user(db)

        from halo.domain.auth.service import AuthService

        async with db.session() as session:
            auth_svc = AuthService(session=session)
            token = auth_svc.create_access_token(user)

        await db.close()

        resp = await client.post(
            "/chat/staff-message",
            json={"conversation_id": "nonexistent", "content": "Hello"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404


class TestPendingHumanPersistence:
    async def test_pending_human_message_persisted(self):
        db = Database(TEST_DSN)
        db.connect()
        async with db.engine.begin() as conn:
            await conn.execute(text(f"TRUNCATE {ALL_TABLES} RESTART IDENTITY CASCADE"))

        customer = await _create_customer(db)

        async with db.session() as session:
            chat_svc = ChatService(session=session)
            conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)
            await chat_svc.update_status(conv.id, ConversationStatus.PENDING_HUMAN)
            await chat_svc.add_message(
                conversation_id=conv.id,
                role=MessageRole.CUSTOMER,
                content="Help me!",
            )
            history = await chat_svc.get_history(conv.id)
            assert len(history) == 1
            assert history[0].content == "Help me!"
            assert history[0].role == MessageRole.CUSTOMER

        await db.close()


class TestHttpEscalation:
    async def test_escalation_not_returned_raw(self):
        db = Database(TEST_DSN)
        db.connect()
        async with db.engine.begin() as conn:
            await conn.execute(text(f"TRUNCATE {ALL_TABLES} RESTART IDENTITY CASCADE"))

        customer = await _create_customer(db)

        import halo.api.deps as deps

        deps._db = db

        app = create_app()
        app.state.active_connections = {}
        app.state.sse_queues = []

        async with db.session() as session:
            chat_svc = ChatService(session=session)
            conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as client:
            resp = await client.post(
                "/chat/message",
                json={
                    "conversation_id": conv.id,
                    "content": "I want to speak to a human",
                },
            )
            body = resp.json()
            assert "ESCALATE_TO_HUMAN:" not in str(body)

        deps._db = None
        await db.close()
