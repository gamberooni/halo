from __future__ import annotations

from booking_agent.domain.chat.models import ConversationStatus, MessageRole
from booking_agent.domain.chat.service import ChatService, messages_to_pydantic_ai
from booking_agent.domain.customers.dao import CustomerDAO
from booking_agent.domain.customers.models import Customer


async def _create_customer(customer_dao: CustomerDAO) -> Customer:
    customer = Customer.new(name="Test Customer", email="test@example.com")
    return await customer_dao.create(customer)


async def test_get_or_create_conversation_new(
    chat_svc: ChatService, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)
    assert conv.customer_id == customer.id
    assert conv.status == ConversationStatus.ACTIVE


async def test_get_or_create_conversation_existing_by_platform(
    chat_svc: ChatService, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv1 = await chat_svc.get_or_create_conversation(
        customer_id=customer.id, platform="whatsapp", platform_conversation_id="wa-1"
    )
    conv2 = await chat_svc.get_or_create_conversation(
        customer_id=customer.id, platform="whatsapp", platform_conversation_id="wa-1"
    )
    assert conv1.id == conv2.id


async def test_add_message(chat_svc: ChatService, customer_dao: CustomerDAO):
    customer = await _create_customer(customer_dao)
    conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)

    msg = await chat_svc.add_message(conv.id, MessageRole.CUSTOMER, "Hello")
    assert msg.content == "Hello"
    assert msg.role == MessageRole.CUSTOMER


async def test_get_history(chat_svc: ChatService, customer_dao: CustomerDAO):
    customer = await _create_customer(customer_dao)
    conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)

    await chat_svc.add_message(conv.id, MessageRole.CUSTOMER, "Hi")
    await chat_svc.add_message(conv.id, MessageRole.ASSISTANT, "Hello!")
    await chat_svc.add_message(conv.id, MessageRole.CUSTOMER, "Book me")

    history = await chat_svc.get_history(conv.id)
    assert len(history) == 3
    assert history[0].role == MessageRole.CUSTOMER


async def test_update_status(chat_svc: ChatService, customer_dao: CustomerDAO):
    customer = await _create_customer(customer_dao)
    conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)

    updated = await chat_svc.update_status(conv.id, ConversationStatus.PENDING_HUMAN)
    assert updated.status == ConversationStatus.PENDING_HUMAN


async def test_list_pending(chat_svc: ChatService, customer_dao: CustomerDAO):
    customer = await _create_customer(customer_dao)
    conv1 = await chat_svc.get_or_create_conversation(customer_id=customer.id)
    conv2 = await chat_svc.get_or_create_conversation(customer_id=customer.id)

    await chat_svc.update_status(conv1.id, ConversationStatus.PENDING_HUMAN)
    await chat_svc.update_status(conv2.id, ConversationStatus.HUMAN_ACTIVE)

    pending = await chat_svc.list_pending()
    assert len(pending) == 2


async def test_messages_to_pydantic_ai_excludes_staff(
    chat_svc: ChatService, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)

    await chat_svc.add_message(conv.id, MessageRole.CUSTOMER, "Hi")
    await chat_svc.add_message(conv.id, MessageRole.ASSISTANT, "Hello!")
    await chat_svc.add_message(conv.id, MessageRole.STAFF, "I'll help")

    history = await chat_svc.get_history(conv.id)
    ai_messages = messages_to_pydantic_ai(history)
    assert len(ai_messages) == 2


async def test_messages_to_pydantic_ai_skip_consecutive_same_role(
    chat_svc: ChatService, customer_dao: CustomerDAO
):
    customer = await _create_customer(customer_dao)
    conv = await chat_svc.get_or_create_conversation(customer_id=customer.id)

    await chat_svc.add_message(conv.id, MessageRole.CUSTOMER, "Hi")
    await chat_svc.add_message(conv.id, MessageRole.CUSTOMER, "Still waiting")
    await chat_svc.add_message(conv.id, MessageRole.ASSISTANT, "Hello!")
    await chat_svc.add_message(conv.id, MessageRole.ASSISTANT, "How can I help?")

    history = await chat_svc.get_history(conv.id)
    ai_messages = messages_to_pydantic_ai(history)
    assert len(ai_messages) == 2
    from pydantic_ai.messages import ModelRequest, ModelResponse

    assert isinstance(ai_messages[0], ModelRequest)
    assert isinstance(ai_messages[1], ModelResponse)
