from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.chat.models import Platform
from halo.domain.customers.models import Customer, CustomerLink, CustomerNote
from halo.exceptions import BadRequestError, NotFoundError
from halo.infrastructure.orm import Appointment as AppointmentORM
from halo.infrastructure.orm import Customer as CustomerORM
from halo.infrastructure.orm import CustomerLink as CustomerLinkORM
from halo.infrastructure.orm import CustomerNote as CustomerNoteORM


@dataclass
class CustomerDAO:
    """CRUD operations for customer records with search capabilities."""

    session: AsyncSession

    async def create(self, customer: Customer) -> Customer:
        self.session.add(customer.to_orm())
        await self.session.commit()
        return customer

    async def get_by_id(self, customer_id: str) -> Customer | None:
        row = await self.session.get(CustomerORM, customer_id)
        return _from_row(row) if row else None

    async def get_by_ids(self, customer_ids: list[str]) -> list[Customer]:
        if not customer_ids:
            return []
        result = await self.session.execute(
            select(CustomerORM).where(CustomerORM.id.in_(customer_ids))
        )
        return [_from_row(r) for r in result.scalars().all()]

    async def get_by_email(self, email: str) -> Customer | None:
        result = await self.session.execute(select(CustomerORM).where(CustomerORM.email == email))
        row = result.scalar_one_or_none()
        return _from_row(row) if row else None

    async def list_all(self, include_inactive: bool = False) -> list[Customer]:
        stmt = select(CustomerORM).order_by(CustomerORM.name)
        if not include_inactive:
            stmt = stmt.where(CustomerORM.is_active.is_(True))
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]

    async def update(self, customer: Customer) -> Customer:
        row = await self.session.get(CustomerORM, customer.id)
        if row is None:
            raise NotFoundError(f"Customer {customer.id} not found")
        row.name = customer.name
        row.email = customer.email
        row.phone = customer.phone
        row.notes = customer.notes
        row.preferred_channel = customer.preferred_channel
        row.preferred_channel_manual = customer.preferred_channel_manual
        row.whatsapp_id = customer.whatsapp_id
        row.messenger_id = customer.messenger_id
        row.instagram_id = customer.instagram_id
        await self.session.commit()
        return customer

    async def deactivate(self, customer_id: str) -> bool:
        row = await self.session.get(CustomerORM, customer_id)
        if row is None:
            return False
        row.is_active = False
        await self.session.commit()
        return True

    async def reactivate(self, customer_id: str) -> bool:
        row = await self.session.get(CustomerORM, customer_id)
        if row is None:
            return False
        row.is_active = True
        await self.session.commit()
        return True

    async def search_by_name(self, query: str) -> list[Customer]:
        stmt = (
            select(CustomerORM)
            .where(CustomerORM.name.ilike(f"%{query}%"))
            .where(CustomerORM.is_active.is_(True))
            .order_by(CustomerORM.name)
            .limit(20)
        )
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]

    async def list_by_employee_appointments(self, employee_ids: list[str]) -> list[Customer]:
        """Return distinct customers who have had appointments with any of the given employees,
        ordered by name. Returns empty list if employee_ids is empty."""
        if not employee_ids:
            return []
        result = await self.session.execute(
            select(CustomerORM)
            .distinct()
            .join(AppointmentORM, CustomerORM.id == AppointmentORM.customer_id)
            .where(AppointmentORM.employee_id.in_(employee_ids))
            .order_by(CustomerORM.name)
        )
        return [_from_row(r) for r in result.scalars().all()]

    async def search_by_phone(self, phone: str) -> list[Customer]:
        stmt = (
            select(CustomerORM)
            .where(CustomerORM.phone == phone)
            .where(CustomerORM.is_active.is_(True))
        )
        result = await self.session.execute(stmt)
        return [_from_row(r) for r in result.scalars().all()]

    async def get_by_platform_id(self, platform: str, platform_id: str) -> Customer | None:
        column_map = {
            "whatsapp": CustomerORM.whatsapp_id,
            "messenger": CustomerORM.messenger_id,
            "instagram": CustomerORM.instagram_id,
        }
        column = column_map.get(platform)
        if column is None:
            raise BadRequestError(f"Unknown platform: {platform}")
        result = await self.session.execute(select(CustomerORM).where(column == platform_id))
        row = result.scalar_one_or_none()
        return _from_row(row) if row else None


@dataclass
class CustomerNoteDAO:
    """CRUD operations for customer notes."""

    session: AsyncSession

    async def create(self, note: CustomerNote) -> CustomerNote:
        self.session.add(note.to_orm())
        await self.session.commit()
        return note

    async def get_by_id(self, note_id: str) -> CustomerNote | None:
        row = await self.session.get(CustomerNoteORM, note_id)
        return _note_from_row(row) if row else None

    async def list_by_customer(self, customer_id: str) -> list[CustomerNote]:
        result = await self.session.execute(
            select(CustomerNoteORM)
            .where(CustomerNoteORM.customer_id == customer_id)
            .order_by(CustomerNoteORM.created_at.desc())
        )
        return [_note_from_row(r) for r in result.scalars().all()]

    async def update(self, note: CustomerNote) -> CustomerNote:
        row = await self.session.get(CustomerNoteORM, note.id)
        if row is None:
            raise NotFoundError(f"Note {note.id} not found")
        row.content = note.content
        await self.session.commit()
        await self.session.refresh(row)
        return _note_from_row(row)

    async def delete(self, note_id: str) -> bool:
        row = await self.session.get(CustomerNoteORM, note_id)
        if row is None:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True


def _from_row(row: CustomerORM) -> Customer:
    return Customer(
        id=row.id,
        name=row.name,
        email=row.email,
        phone=row.phone,
        notes=row.notes,
        is_active=row.is_active,
        preferred_channel=Platform(row.preferred_channel) if row.preferred_channel else None,
        preferred_channel_manual=row.preferred_channel_manual,
        whatsapp_id=row.whatsapp_id,
        messenger_id=row.messenger_id,
        instagram_id=row.instagram_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _note_from_row(row: CustomerNoteORM) -> CustomerNote:
    return CustomerNote(
        id=row.id,
        customer_id=row.customer_id,
        author_id=row.author_id,
        content=row.content,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class CustomerLinkDAO:
    """CRUD operations for customer-account linking and alias resolution."""

    session: AsyncSession

    async def link(
        self, primary_id: str, linked_id: str, admin_user_id: str | None
    ) -> CustomerLink:
        link = CustomerLink.new(
            primary_customer_id=primary_id,
            linked_customer_id=linked_id,
            linked_by=admin_user_id,
        )
        self.session.add(link.to_orm())
        await self.session.commit()
        return link

    async def unlink(self, linked_id: str) -> bool:
        result = await self.session.execute(
            select(CustomerLinkORM).where(CustomerLinkORM.linked_customer_id == linked_id)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    async def get_primary_for(self, linked_id: str) -> Customer | None:
        result = await self.session.execute(
            select(CustomerLinkORM).where(CustomerLinkORM.linked_customer_id == linked_id)
        )
        link_row = result.scalar_one_or_none()
        if link_row is None:
            return None
        customer_row = await self.session.get(CustomerORM, link_row.primary_customer_id)
        return _from_row(customer_row) if customer_row else None

    async def get_linked_ids(self, primary_id: str) -> list[str]:
        result = await self.session.execute(
            select(CustomerLinkORM.linked_customer_id).where(
                CustomerLinkORM.primary_customer_id == primary_id
            )
        )
        return [row[0] for row in result.all()]

    async def get_link(self, linked_id: str) -> CustomerLink | None:
        result = await self.session.execute(
            select(CustomerLinkORM).where(CustomerLinkORM.linked_customer_id == linked_id)
        )
        row = result.scalar_one_or_none()
        return _link_from_row(row) if row else None

    async def is_linked(self, customer_id: str) -> bool:
        result = await self.session.execute(
            select(CustomerLinkORM).where(CustomerLinkORM.linked_customer_id == customer_id)
        )
        return result.scalar_one_or_none() is not None


async def resolve_to_primary(session: AsyncSession, customer_id: str) -> Customer:
    dao = CustomerLinkDAO(session)
    primary = await dao.get_primary_for(customer_id)
    if primary is not None:
        return primary
    customer_dao = CustomerDAO(session)
    customer = await customer_dao.get_by_id(customer_id)
    if customer is None:
        raise NotFoundError(f"Customer {customer_id} not found")
    return customer


def _link_from_row(row: CustomerLinkORM) -> CustomerLink:
    return CustomerLink(
        id=row.id,
        primary_customer_id=row.primary_customer_id,
        linked_customer_id=row.linked_customer_id,
        linked_by=row.linked_by,
        created_at=row.created_at,
    )
