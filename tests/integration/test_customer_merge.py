from __future__ import annotations

import pytest

from halo.domain.customers.dao import CustomerLinkDAO
from halo.domain.customers.models import Customer
from halo.domain.customers.merge_service import CustomerMergeService
from halo.exceptions import ConflictError, NotFoundError


class TestCustomerMergeService:
    async def test_preview_returns_profiles(self, session, customer_dao):
        c1 = Customer.new("Primary", "merge_p@example.com", phone="555-0001")
        c2 = Customer.new("Linked", "merge_l@example.com", phone="555-0002")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        svc = CustomerMergeService(session=session)
        preview = await svc.preview(c1.id, c2.id)

        assert preview.primary.name == "Primary"
        assert preview.primary.email == "merge_p@example.com"
        assert preview.linked.name == "Linked"
        assert preview.linked.email == "merge_l@example.com"

    async def test_preview_no_mutation(self, session, customer_dao):
        c1 = Customer.new("Primary", "preview_no@example.com")
        c2 = Customer.new("Linked", "preview_ln@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        svc = CustomerMergeService(session=session)
        await svc.preview(c1.id, c2.id)

        link_dao = CustomerLinkDAO(session)
        assert await link_dao.is_linked(c2.id) is False

    async def test_execute_creates_link(self, session, customer_dao):
        c1 = Customer.new("Primary", "exec_p@example.com")
        c2 = Customer.new("Linked", "exec_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        svc = CustomerMergeService(session=session)
        link = await svc.execute(c1.id, c2.id, None)

        assert link.primary_customer_id == c1.id
        assert link.linked_customer_id == c2.id

        link_dao = CustomerLinkDAO(session)
        assert await link_dao.is_linked(c2.id) is True

    async def test_execute_already_linked_raises(self, session, customer_dao):
        c1 = Customer.new("Primary", "exec2_p@example.com")
        c2 = Customer.new("Linked", "exec2_l@example.com")
        c3 = Customer.new("Another", "exec2_a@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)
        await customer_dao.create(c3)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        svc = CustomerMergeService(session=session)
        with pytest.raises(ConflictError, match="already linked"):
            await svc.execute(c3.id, c2.id, None)

    async def test_preview_not_found_raises(self, session):
        svc = CustomerMergeService(session=session)
        with pytest.raises(NotFoundError, match="not found"):
            await svc.preview("nonexistent", "also_nonexistent")

    async def test_execute_not_found_raises(self, session):
        svc = CustomerMergeService(session=session)
        with pytest.raises(NotFoundError, match="not found"):
            await svc.execute("nonexistent", "also_nonexistent", None)
