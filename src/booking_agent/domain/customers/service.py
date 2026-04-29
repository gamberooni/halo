from __future__ import annotations

import logging
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.chat.models import Platform
from booking_agent.domain.customers.dao import CustomerDAO, CustomerNoteDAO
from booking_agent.domain.customers.models import Customer, CustomerNote

logger = logging.getLogger(__name__)


@dataclass
class CustomerService:
    session: AsyncSession
    _dao: CustomerDAO = field(init=False)
    _note_dao: CustomerNoteDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = CustomerDAO(self.session)
        self._note_dao = CustomerNoteDAO(self.session)

    async def create(
        self,
        name: str,
        email: str,
        phone: str | None = None,
        notes: str | None = None,
    ) -> Customer:
        customer = Customer.new(name=name, email=email, phone=phone, notes=notes)
        return await self._dao.create(customer)

    async def get_or_create(
        self,
        name: str,
        email: str,
        phone: str | None = None,
    ) -> Customer:
        existing = await self._dao.get_by_email(email)
        if existing is not None:
            return existing
        customer = Customer.new(name=name, email=email, phone=phone)
        return await self._dao.create(customer)

    async def get(self, customer_id: str) -> Customer:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            raise ValueError(f"Customer {customer_id} not found")
        return customer

    async def list(self, include_inactive: bool = False) -> list[Customer]:
        return await self._dao.list_all(include_inactive=include_inactive)

    async def update(
        self,
        customer_id: str,
        name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        preferred_channel: Platform | None = None,
        clear_preferred_channel: bool = False,
    ) -> Customer:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            raise ValueError(f"Customer {customer_id} not found")
        if name is not None:
            customer.name = name
        if email is not None:
            customer.email = email
        if phone is not None:
            customer.phone = phone
        if clear_preferred_channel:
            customer.preferred_channel = None
            customer.preferred_channel_manual = False
        elif preferred_channel is not None:
            customer.preferred_channel = preferred_channel
            customer.preferred_channel_manual = True
        return await self._dao.update(customer)

    async def deactivate(self, customer_id: str) -> bool:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            raise ValueError(f"Customer {customer_id} not found")
        return await self._dao.deactivate(customer_id)

    async def reactivate(self, customer_id: str) -> bool:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            raise ValueError(f"Customer {customer_id} not found")
        return await self._dao.reactivate(customer_id)

    async def set_preferred_channel_if_unset(self, customer_id: str, platform: Platform) -> None:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            return
        if customer.preferred_channel_manual:
            return
        if customer.preferred_channel == platform:
            return
        customer.preferred_channel = platform
        await self._dao.update(customer)

    # --- Staff notes ---

    async def add_note(self, customer_id: str, author_id: str | None, content: str) -> CustomerNote:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            raise ValueError(f"Customer {customer_id} not found")
        note = CustomerNote.new(customer_id=customer_id, author_id=author_id, content=content)
        return await self._note_dao.create(note)

    async def list_notes(self, customer_id: str) -> list[CustomerNote]:
        return await self._note_dao.list_by_customer(customer_id)

    async def update_note(self, note_id: str, content: str) -> CustomerNote:
        note = await self._note_dao.get_by_id(note_id)
        if note is None:
            raise ValueError(f"Note {note_id} not found")
        note.content = content
        return await self._note_dao.update(note)

    async def delete_note(self, note_id: str) -> bool:
        note = await self._note_dao.get_by_id(note_id)
        if note is None:
            raise ValueError(f"Note {note_id} not found")
        return await self._note_dao.delete(note_id)
