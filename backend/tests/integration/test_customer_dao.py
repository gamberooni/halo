from __future__ import annotations

import pytest

from halo.domain.customers.dao import (
    CustomerLinkDAO,
    resolve_to_primary,
)
from halo.domain.customers.models import Customer
from halo.exceptions import BadRequestError, NotFoundError


class TestCustomerDAOSearch:
    async def test_search_by_name_finds_active(self, session, customer_dao):
        c1 = Customer.new("John Smith", "john.smith@example.com")
        c2 = Customer.new("John Doe", "john.doe@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        results = await customer_dao.search_by_name("john")
        assert len(results) == 2
        names = {r.name for r in results}
        assert names == {"John Smith", "John Doe"}

    async def test_search_by_name_excludes_inactive(self, session, customer_dao):
        c1 = Customer.new("John Active", "john.active@example.com")
        await customer_dao.create(c1)

        from uuid import uuid4

        c2 = Customer(
            id=str(uuid4()),
            name="John Inactive",
            email="john.inactive@example.com",
            is_active=False,
        )
        await customer_dao.create(c2)

        results = await customer_dao.search_by_name("john")
        assert len(results) == 1
        assert results[0].name == "John Active"

    async def test_search_by_name_no_match(self, session, customer_dao):
        results = await customer_dao.search_by_name("xyzabc")
        assert results == []

    async def test_search_by_phone_finds_exact(self, session, customer_dao):
        c1 = Customer.new("Phone Guy", "phone@example.com", phone="5551234")
        await customer_dao.create(c1)
        c2 = Customer.new("No Phone", "nophone@example.com")
        await customer_dao.create(c2)

        results = await customer_dao.search_by_phone("5551234")
        assert len(results) == 1
        assert results[0].name == "Phone Guy"

    async def test_search_by_phone_no_match(self, session, customer_dao):
        results = await customer_dao.search_by_phone("0000000")
        assert results == []

    async def test_get_by_platform_id_whatsapp(self, session, customer_dao):
        c1 = Customer.new("WA User", "wa@example.com", whatsapp_id="551234567890")
        await customer_dao.create(c1)

        result = await customer_dao.get_by_platform_id("whatsapp", "551234567890")
        assert result is not None
        assert result.name == "WA User"

    async def test_get_by_platform_id_messenger(self, session, customer_dao):
        c1 = Customer.new("MSG User", "msg@example.com", messenger_id="msg123")
        await customer_dao.create(c1)

        result = await customer_dao.get_by_platform_id("messenger", "msg123")
        assert result is not None
        assert result.name == "MSG User"

    async def test_get_by_platform_id_instagram(self, session, customer_dao):
        c1 = Customer.new("IG User", "ig@example.com", instagram_id="ig123")
        await customer_dao.create(c1)

        result = await customer_dao.get_by_platform_id("instagram", "ig123")
        assert result is not None
        assert result.name == "IG User"

    async def test_get_by_platform_id_no_match(self, session, customer_dao):
        result = await customer_dao.get_by_platform_id("whatsapp", "unknown")
        assert result is None

    async def test_get_by_platform_id_unknown_platform(self, session, customer_dao):
        with pytest.raises(BadRequestError, match="Unknown platform"):
            await customer_dao.get_by_platform_id("wechat", "id123")


class TestCustomerLinkDAO:
    async def test_link_creates_row(self, session, customer_dao):
        c1 = Customer.new("Primary", "primary@example.com")
        c2 = Customer.new("Linked", "linked@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        link = await link_dao.link(c1.id, c2.id, None)

        assert link.primary_customer_id == c1.id
        assert link.linked_customer_id == c2.id
        assert link.linked_by is None

    async def test_unlink_removes_row(self, session, customer_dao):
        c1 = Customer.new("Primary", "primary2@example.com")
        c2 = Customer.new("Linked", "linked2@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        result = await link_dao.unlink(c2.id)
        assert result is True

    async def test_unlink_nonexistent(self, session):
        link_dao = CustomerLinkDAO(session)
        result = await link_dao.unlink("nonexistent")
        assert result is False

    async def test_get_primary_for_resolves(self, session, customer_dao):
        c1 = Customer.new("Primary", "primary3@example.com")
        c2 = Customer.new("Linked", "linked3@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        primary = await link_dao.get_primary_for(c2.id)
        assert primary is not None
        assert primary.id == c1.id
        assert primary.name == "Primary"

    async def test_get_primary_for_unlinked(self, session, customer_dao):
        c1 = Customer.new("Independent", "indep@example.com")
        await customer_dao.create(c1)

        link_dao = CustomerLinkDAO(session)
        result = await link_dao.get_primary_for(c1.id)
        assert result is None

    async def test_get_linked_ids(self, session, customer_dao):
        c1 = Customer.new("Primary", "primary4@example.com")
        c2 = Customer.new("Linked A", "linked_a@example.com")
        c3 = Customer.new("Linked B", "linked_b@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)
        await customer_dao.create(c3)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)
        await link_dao.link(c1.id, c3.id, None)

        ids = await link_dao.get_linked_ids(c1.id)
        assert len(ids) == 2
        assert c2.id in ids
        assert c3.id in ids

    async def test_get_linked_ids_none(self, session, customer_dao):
        c1 = Customer.new("Primary", "primary5@example.com")
        await customer_dao.create(c1)

        link_dao = CustomerLinkDAO(session)
        ids = await link_dao.get_linked_ids(c1.id)
        assert ids == []

    async def test_is_linked(self, session, customer_dao):
        c1 = Customer.new("Primary", "primary6@example.com")
        c2 = Customer.new("Linked", "linked6@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        assert await link_dao.is_linked(c2.id) is False
        await link_dao.link(c1.id, c2.id, None)
        assert await link_dao.is_linked(c2.id) is True
        assert await link_dao.is_linked(c1.id) is False


class TestResolveToPrimary:
    async def test_linked_resolves_to_primary(self, session, customer_dao):
        c1 = Customer.new("Primary", "resolve_p@example.com")
        c2 = Customer.new("Linked", "resolve_l@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        result = await resolve_to_primary(session, c2.id)
        assert result.id == c1.id
        assert result.name == "Primary"

    async def test_unlinked_resolves_to_self(self, session, customer_dao):
        c1 = Customer.new("Independent", "resolve_i@example.com")
        await customer_dao.create(c1)

        result = await resolve_to_primary(session, c1.id)
        assert result.id == c1.id

    async def test_primary_resolves_to_self(self, session, customer_dao):
        c1 = Customer.new("Primary", "resolve_pri@example.com")
        c2 = Customer.new("Linked", "resolve_l2@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        link_dao = CustomerLinkDAO(session)
        await link_dao.link(c1.id, c2.id, None)

        result = await resolve_to_primary(session, c1.id)
        assert result.id == c1.id

    async def test_not_found_raises(self, session):
        with pytest.raises(NotFoundError, match="not found"):
            await resolve_to_primary(session, "nonexistent-id")
