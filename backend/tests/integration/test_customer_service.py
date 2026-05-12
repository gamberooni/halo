from __future__ import annotations

import pytest

from halo.domain.customers.dao import CustomerLinkDAO
from halo.domain.customers.models import Customer
from halo.domain.customers.service import CustomerService
from halo.exceptions import BadRequestError, ConflictError, NotFoundError


class TestCustomerServiceLinkResolution:
    async def test_get_resolves_to_primary(self, session, customer_dao):
        c1 = Customer.new("Primary", "svc_p@example.com")
        c2 = Customer.new("Linked", "svc_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        svc = CustomerService(session=session)
        result = await svc.get(c2.id)
        assert result.id == c1.id
        assert result.name == "Primary"

    async def test_get_or_create_resolves_primary(self, session, customer_dao):
        c1 = Customer.new("Primary", "gorc_p@example.com")
        c2 = Customer.new("Linked", "gorc_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        svc = CustomerService(session=session)
        result = await svc.get_or_create("Bob", "gorc_l@example.com")
        assert result.id == c1.id
        assert result.name == "Primary"

    async def test_get_or_create_creates_new(self, session):
        svc = CustomerService(session=session)
        result = await svc.get_or_create("New", "new@example.com")
        assert result.name == "New"
        assert result.email == "new@example.com"

    async def test_update_resolves_to_primary(self, session, customer_dao):
        c1 = Customer.new("Primary", "upd_p@example.com")
        c2 = Customer.new("Linked", "upd_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        svc = CustomerService(session=session)
        result = await svc.update(c2.id, name="Updated Name")
        assert result.id == c1.id
        assert result.name == "Updated Name"

        updated = await customer_dao.get_by_id(c1.id)
        assert updated is not None
        assert updated.name == "Updated Name"

    async def test_deactivate_resolves_to_primary(self, session, customer_dao):
        c1 = Customer.new("Primary", "deact_p@example.com")
        c2 = Customer.new("Linked", "deact_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        svc = CustomerService(session=session)
        result = await svc.deactivate(c2.id)
        assert result is True

        primary = await customer_dao.get_by_id(c1.id)
        assert primary is not None
        assert primary.is_active is False

    async def test_reactivate_resolves_to_primary(self, session, customer_dao):
        from uuid import uuid4

        c1 = Customer(id=str(uuid4()), name="Primary", email="react_p@example.com", is_active=False)
        c2 = Customer.new("Linked", "react_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        svc = CustomerService(session=session)
        result = await svc.reactivate(c2.id)
        assert result is True

        primary = await customer_dao.get_by_id(c1.id)
        assert primary is not None
        assert primary.is_active is True

    async def test_get_not_found_raises(self, session):
        svc = CustomerService(session=session)
        with pytest.raises(NotFoundError, match="not found"):
            await svc.get("nonexistent")


class TestCustomerServiceLinkOperations:
    async def test_link_creates_relationship(self, session, customer_dao):
        c1 = Customer.new("Primary", "link_p@example.com")
        c2 = Customer.new("Linked", "link_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        svc = CustomerService(session=session)
        link = await svc.link(c1.id, c2.id, None)
        assert link.primary_customer_id == c1.id
        assert link.linked_customer_id == c2.id

    async def test_link_self_raises(self, session, customer_dao):
        c1 = Customer.new("Self", "self@example.com")
        await customer_dao.create(c1)

        svc = CustomerService(session=session)
        with pytest.raises(BadRequestError, match="itself"):
            await svc.link(c1.id, c1.id, None)

    async def test_link_already_linked_raises(self, session, customer_dao):
        c1 = Customer.new("Primary", "dup_p@example.com")
        c2 = Customer.new("Linked", "dup_l@example.com")
        c3 = Customer.new("Another Primary", "dup_ap@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)
        await customer_dao.create(c3)

        svc = CustomerService(session=session)
        await svc.link(c1.id, c2.id, None)
        with pytest.raises(ConflictError, match="already linked"):
            await svc.link(c3.id, c2.id, None)

    async def test_unlink_removes_relationship(self, session, customer_dao):
        c1 = Customer.new("Primary", "unlink_p@example.com")
        c2 = Customer.new("Linked", "unlink_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        svc = CustomerService(session=session)
        await svc.link(c1.id, c2.id, None)
        result = await svc.unlink(c2.id)
        assert result is True

        link_dao = CustomerLinkDAO(session)
        assert await link_dao.is_linked(c2.id) is False

    async def test_unlink_not_linked_raises(self, session, customer_dao):
        c1 = Customer.new("Independent", "unlink_i@example.com")
        await customer_dao.create(c1)

        svc = CustomerService(session=session)
        with pytest.raises(ConflictError, match="not currently linked"):
            await svc.unlink(c1.id)

    async def test_get_linked_returns_aliases(self, session, customer_dao):
        c1 = Customer.new("Primary", "gl_p@example.com")
        c2 = Customer.new("Alias A", "gl_a@example.com")
        c3 = Customer.new("Alias B", "gl_b@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)
        await customer_dao.create(c3)

        svc = CustomerService(session=session)
        await svc.link(c1.id, c2.id, None)
        await svc.link(c1.id, c3.id, None)

        linked = await svc.get_linked(c1.id)
        assert len(linked) == 2
        names = {c.name for c in linked}
        assert names == {"Alias A", "Alias B"}

    async def test_get_linked_none_found_raises(self, session):
        svc = CustomerService(session=session)
        with pytest.raises(NotFoundError, match="not found"):
            await svc.get_linked("nonexistent")
