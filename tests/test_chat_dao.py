from __future__ import annotations

from booking_agent.domain.chat.dao import ConversationDAO, MessageDAO
from booking_agent.domain.chat.models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
)
from booking_agent.domain.customers.dao import CustomerDAO
from booking_agent.domain.customers.models import Customer


async def _create_customer(customer_dao: CustomerDAO) -> Customer:
    customer = Customer.new(name="Test Customer", email="test@example.com")
    return await customer_dao.create(customer)


async def test_conversation_create(
    conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = Conversation.new(customer_id=customer.id)
    result = await conv_dao.create(conv)
    assert result.id == conv.id
    assert result.customer_id == customer.id
    assert result.status == ConversationStatus.ACTIVE


async def test_conversation_get_by_id(
    conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = Conversation.new(customer_id=customer.id)
    await conv_dao.create(conv)

    found = await conv_dao.get_by_id(conv.id)
    assert found is not None
    assert found.id == conv.id

    not_found = await conv_dao.get_by_id("nonexistent")
    assert not_found is None


async def test_conversation_get_by_platform(
    conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = Conversation.new(
        customer_id=customer.id,
        platform="whatsapp",
        platform_conversation_id="wa-123",
    )
    await conv_dao.create(conv)

    found = await conv_dao.get_by_platform("whatsapp", "wa-123")
    assert found is not None
    assert found.id == conv.id

    not_found = await conv_dao.get_by_platform("telegram", "tg-456")
    assert not_found is None


async def test_conversation_update_status(
    conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = Conversation.new(customer_id=customer.id)
    await conv_dao.create(conv)

    updated = await conv_dao.update_status(conv.id, ConversationStatus.PENDING_HUMAN)
    assert updated.status == ConversationStatus.PENDING_HUMAN


async def test_conversation_list_by_status(
    conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv1 = Conversation.new(customer_id=customer.id)
    conv2 = Conversation.new(customer_id=customer.id)
    await conv_dao.create(conv1)
    await conv_dao.create(conv2)
    await conv_dao.update_status(conv1.id, ConversationStatus.PENDING_HUMAN)

    active = await conv_dao.list_by_status(ConversationStatus.ACTIVE)
    assert len(active) == 1
    assert active[0].id == conv2.id

    pending = await conv_dao.list_by_status(ConversationStatus.PENDING_HUMAN)
    assert len(pending) == 1
    assert pending[0].id == conv1.id


async def test_message_create(
    msg_dao: MessageDAO, conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = Conversation.new(customer_id=customer.id)
    await conv_dao.create(conv)

    msg = Message.new(
        conversation_id=conv.id, role=MessageRole.CUSTOMER, content="Hello"
    )
    result = await msg_dao.create(msg)
    assert result.id == msg.id
    assert result.content == "Hello"


async def test_message_list_by_conversation(
    msg_dao: MessageDAO, conv_dao: ConversationDAO, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = Conversation.new(customer_id=customer.id)
    await conv_dao.create(conv)

    await msg_dao.create(Message.new(conv.id, MessageRole.CUSTOMER, "First"))
    await msg_dao.create(Message.new(conv.id, MessageRole.ASSISTANT, "Second"))
    await msg_dao.create(Message.new(conv.id, MessageRole.CUSTOMER, "Third"))

    messages = await msg_dao.list_by_conversation(conv.id)
    assert len(messages) == 3
    assert messages[0].content == "First"
    assert messages[1].content == "Second"
    assert messages[2].content == "Third"
