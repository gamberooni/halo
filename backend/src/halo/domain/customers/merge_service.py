from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.customers.dao import CustomerDAO, CustomerLinkDAO
from halo.domain.customers.models import CustomerLink
from halo.exceptions import BadRequestError, ConflictError, NotFoundError
from halo.infrastructure.orm import Appointment as AppointmentORM
from halo.infrastructure.orm import BlastRecipient as BlastRecipientORM
from halo.infrastructure.orm import Conversation as ConversationORM
from halo.infrastructure.orm import CustomerNote as CustomerNoteORM


class CustomerProfile(BaseModel):
    id: str
    name: str
    email: str
    phone: str | None = None


class MergePreviewResponse(BaseModel):
    primary: CustomerProfile
    linked: CustomerProfile
    appointments: int
    conversations: int
    notes: int
    blasts: int


@dataclass
class CustomerMergeService:
    session: AsyncSession

    async def preview(self, primary_id: str, linked_id: str) -> MergePreviewResponse:
        dao = CustomerDAO(self.session)
        primary = await dao.get_by_id(primary_id)
        if primary is None:
            raise NotFoundError(f"Customer {primary_id} not found")
        linked = await dao.get_by_id(linked_id)
        if linked is None:
            raise NotFoundError(f"Customer {linked_id} not found")

        primary_profile = CustomerProfile(
            id=primary.id, name=primary.name, email=primary.email, phone=primary.phone
        )
        linked_profile = CustomerProfile(
            id=linked.id, name=linked.name, email=linked.email, phone=linked.phone
        )

        counts = await self._get_counts(primary_id, linked_id)

        return MergePreviewResponse(
            primary=primary_profile,
            linked=linked_profile,
            appointments=counts["appointments"],
            conversations=counts["conversations"],
            notes=counts["notes"],
            blasts=counts["blasts"],
        )

    async def execute(
        self, primary_id: str, linked_id: str, admin_user_id: str | None
    ) -> CustomerLink:
        if primary_id == linked_id:
            raise BadRequestError("Cannot link a customer to itself")

        dao = CustomerDAO(self.session)
        primary = await dao.get_by_id(primary_id)
        if primary is None:
            raise NotFoundError(f"Customer {primary_id} not found")
        linked = await dao.get_by_id(linked_id)
        if linked is None:
            raise NotFoundError(f"Customer {linked_id} not found")

        link_dao = CustomerLinkDAO(self.session)
        if await link_dao.is_linked(linked_id):
            existing_link = await link_dao.get_link(linked_id)
            if existing_link:
                parent = await dao.get_by_id(existing_link.primary_customer_id)
                parent_label = f"{parent.name} ({parent.email})" if parent else "another customer"
            else:
                parent_label = "another customer"
            raise ConflictError(
                f"{linked.name} ({linked.email}) is already linked as an alias of {parent_label}"
            )
        if await link_dao.is_linked(primary_id):
            existing_link = await link_dao.get_link(primary_id)
            if existing_link:
                parent = await dao.get_by_id(existing_link.primary_customer_id)
                parent_label = f"{parent.name} ({parent.email})" if parent else "another customer"
            else:
                parent_label = "another customer"
            raise ConflictError(
                f"{primary.name} ({primary.email}) is already linked as an alias of {parent_label}"
            )

        return await link_dao.link(primary_id, linked_id, admin_user_id)

    async def _get_counts(self, primary_id: str, linked_id: str) -> dict[str, int]:
        customer_ids = [primary_id, linked_id]

        appt_count = await self.session.scalar(
            select(func.count()).where(AppointmentORM.customer_id.in_(customer_ids))
        )

        conv_count = await self.session.scalar(
            select(func.count()).where(ConversationORM.customer_id.in_(customer_ids))
        )

        note_count = await self.session.scalar(
            select(func.count()).where(CustomerNoteORM.customer_id.in_(customer_ids))
        )

        blast_count = await self.session.scalar(
            select(func.count()).where(BlastRecipientORM.customer_id.in_(customer_ids))
        )

        return {
            "appointments": appt_count or 0,
            "conversations": conv_count or 0,
            "notes": note_count or 0,
            "blasts": blast_count or 0,
        }
