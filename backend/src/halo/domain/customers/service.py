from __future__ import annotations

import logging
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.chat.models import Platform
from halo.domain.customers.dao import (
    CustomerDAO,
    CustomerLinkDAO,
    CustomerNoteDAO,
    resolve_to_primary,
)
from halo.domain.customers.models import Customer, CustomerLink, CustomerNote
from halo.exceptions import BadRequestError, ConflictError, NotFoundError

logger = logging.getLogger(__name__)


@dataclass
class CustomerService:
    """Manages customer lifecycle: create, update, activate/deactivate, alias linking, and notes."""

    session: AsyncSession
    _dao: CustomerDAO = field(init=False)
    _link_dao: CustomerLinkDAO = field(init=False)
    _note_dao: CustomerNoteDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = CustomerDAO(self.session)
        self._link_dao = CustomerLinkDAO(self.session)
        self._note_dao = CustomerNoteDAO(self.session)

    async def create(
        self,
        name: str,
        email: str,
        phone: str | None = None,
        notes: str | None = None,
        whatsapp_id: str | None = None,
        messenger_id: str | None = None,
        instagram_id: str | None = None,
    ) -> Customer:
        customer = Customer.new(
            name=name,
            email=email,
            phone=phone,
            notes=notes,
            whatsapp_id=whatsapp_id,
            messenger_id=messenger_id,
            instagram_id=instagram_id,
        )
        return await self._dao.create(customer)

    async def get_or_create(
        self,
        name: str,
        email: str,
        phone: str | None = None,
        whatsapp_id: str | None = None,
        messenger_id: str | None = None,
        instagram_id: str | None = None,
    ) -> Customer:
        existing = await self._dao.get_by_email(email)
        if existing is not None:
            updated = False
            if existing.phone is None and phone is not None:
                existing.phone = phone
                updated = True
            if existing.whatsapp_id is None and whatsapp_id is not None:
                existing.whatsapp_id = whatsapp_id
                updated = True
            if existing.messenger_id is None and messenger_id is not None:
                existing.messenger_id = messenger_id
                updated = True
            if existing.instagram_id is None and instagram_id is not None:
                existing.instagram_id = instagram_id
                updated = True
            if updated:
                await self._dao.update(existing)
            return await resolve_to_primary(self.session, existing.id)
        customer = Customer.new(
            name=name,
            email=email,
            phone=phone,
            whatsapp_id=whatsapp_id,
            messenger_id=messenger_id,
            instagram_id=instagram_id,
        )
        return await self._dao.create(customer)

    async def get(self, customer_id: str) -> Customer:
        return await resolve_to_primary(self.session, customer_id)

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
        primary = await self.get(customer_id)
        if name is not None:
            primary.name = name
        if email is not None:
            primary.email = email
        if phone is not None:
            primary.phone = phone
        if clear_preferred_channel:
            primary.preferred_channel = None
            primary.preferred_channel_manual = False
        elif preferred_channel is not None:
            primary.preferred_channel = preferred_channel
            primary.preferred_channel_manual = True
        return await self._dao.update(primary)

    async def deactivate(self, customer_id: str) -> bool:
        primary = await self.get(customer_id)
        return await self._dao.deactivate(primary.id)

    async def reactivate(self, customer_id: str) -> bool:
        primary = await self.get(customer_id)
        return await self._dao.reactivate(primary.id)

    async def link(self, primary_id: str, linked_id: str, admin_id: str | None) -> CustomerLink:
        if primary_id == linked_id:
            raise BadRequestError("Cannot link a customer to itself")
        primary = await self._dao.get_by_id(primary_id)
        if primary is None:
            raise NotFoundError(f"Customer {primary_id} not found")
        linked = await self._dao.get_by_id(linked_id)
        if linked is None:
            raise NotFoundError(f"Customer {linked_id} not found")
        is_linked = await self._link_dao.is_linked(linked_id)
        if is_linked:
            existing_link = await self._link_dao.get_link(linked_id)
            if existing_link:
                parent = await self._dao.get_by_id(existing_link.primary_customer_id)
                parent_label = f"{parent.name} ({parent.email})" if parent else "another customer"
            else:
                parent_label = "another customer"
            raise ConflictError(
                f"{linked.name} ({linked.email}) is already linked as an alias of {parent_label}"
            )
        is_linked_primary = await self._link_dao.is_linked(primary_id)
        if is_linked_primary:
            existing_link = await self._link_dao.get_link(primary_id)
            if existing_link:
                parent = await self._dao.get_by_id(existing_link.primary_customer_id)
                parent_label = f"{parent.name} ({parent.email})" if parent else "another customer"
            else:
                parent_label = "another customer"
            raise ConflictError(
                f"{primary.name} ({primary.email}) is already linked as an alias of {parent_label}"
            )
        return await self._link_dao.link(primary_id, linked_id, admin_id)

    async def unlink(self, linked_id: str) -> bool:
        existing = await self._link_dao.get_link(linked_id)
        if existing is None:
            cust = await self._dao.get_by_id(linked_id)
            label = f"{cust.name} ({cust.email})" if cust else linked_id
            raise ConflictError(f"{label} is not currently linked")
        return await self._link_dao.unlink(linked_id)

    async def get_linked(self, customer_id: str) -> list[Customer]:
        customer = await self._dao.get_by_id(customer_id)
        if customer is None:
            raise NotFoundError(f"Customer {customer_id} not found")

        primary = await self._link_dao.get_primary_for(customer_id)
        effective_primary_id = primary.id if primary else customer.id

        linked_ids = await self._link_dao.get_linked_ids(effective_primary_id)
        all_ids = list(({effective_primary_id} | set(linked_ids)) - {customer_id})

        return await self._dao.get_by_ids(all_ids)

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
            raise NotFoundError(f"Customer {customer_id} not found")
        note = CustomerNote.new(customer_id=customer_id, author_id=author_id, content=content)
        return await self._note_dao.create(note)

    async def list_notes(self, customer_id: str) -> list[CustomerNote]:
        return await self._note_dao.list_by_customer(customer_id)

    async def update_note(self, note_id: str, content: str) -> CustomerNote:
        note = await self._note_dao.get_by_id(note_id)
        if note is None:
            raise NotFoundError(f"Note {note_id} not found")
        note.content = content
        return await self._note_dao.update(note)

    async def delete_note(self, note_id: str) -> bool:
        note = await self._note_dao.get_by_id(note_id)
        if note is None:
            raise NotFoundError(f"Note {note_id} not found")
        return await self._note_dao.delete(note_id)
