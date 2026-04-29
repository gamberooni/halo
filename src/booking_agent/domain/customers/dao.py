from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.chat.models import Platform
from booking_agent.domain.customers.models import Customer, CustomerNote
from booking_agent.infrastructure.orm import Customer as CustomerORM
from booking_agent.infrastructure.orm import CustomerNote as CustomerNoteORM


@dataclass
class CustomerDAO:
    session: AsyncSession

    async def create(self, customer: Customer) -> Customer:
        self.session.add(customer.to_orm())
        await self.session.commit()
        return customer

    async def get_by_id(self, customer_id: str) -> Customer | None:
        row = await self.session.get(CustomerORM, customer_id)
        return _from_row(row) if row else None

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
            raise ValueError(f"Customer {customer.id} not found")
        row.name = customer.name
        row.email = customer.email
        row.phone = customer.phone
        row.notes = customer.notes
        row.preferred_channel = customer.preferred_channel
        row.preferred_channel_manual = customer.preferred_channel_manual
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


@dataclass
class CustomerNoteDAO:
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
            raise ValueError(f"Note {note.id} not found")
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
