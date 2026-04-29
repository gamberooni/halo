from __future__ import annotations


from booking_agent.domain.customers.dao import CustomerDAO
from booking_agent.domain.customers.models import Customer


class TestCustomerDAO:
    async def test_create_and_get_by_id(self, customer_dao: CustomerDAO):
        c = Customer.new("Alice", "alice@example.com", notes="VIP")
        await customer_dao.create(c)
        result = await customer_dao.get_by_id(c.id)
        assert result is not None
        assert result.name == "Alice"
        assert result.notes == "VIP"
        assert result.is_active is True

    async def test_get_by_email(self, customer_dao: CustomerDAO):
        c = Customer.new("Bob", "bob@example.com")
        await customer_dao.create(c)
        result = await customer_dao.get_by_email("bob@example.com")
        assert result is not None
        assert result.id == c.id

    async def test_get_by_unknown_email_returns_none(self, customer_dao: CustomerDAO):
        assert await customer_dao.get_by_email("unknown@example.com") is None

    async def test_list_all_excludes_inactive_by_default(
        self, customer_dao: CustomerDAO
    ):
        active = Customer.new("Active", "active@example.com")
        inactive = Customer.new("Inactive", "inactive@example.com")
        await customer_dao.create(active)
        await customer_dao.create(inactive)
        await customer_dao.deactivate(inactive.id)

        results = await customer_dao.list_all()
        ids = [r.id for r in results]
        assert active.id in ids
        assert inactive.id not in ids

    async def test_list_all_with_inactive(self, customer_dao: CustomerDAO):
        active = Customer.new("A", "a@example.com")
        inactive = Customer.new("B", "b@example.com")
        await customer_dao.create(active)
        await customer_dao.create(inactive)
        await customer_dao.deactivate(inactive.id)

        results = await customer_dao.list_all(include_inactive=True)
        assert len(results) == 2

    async def test_deactivate_retains_record(self, customer_dao: CustomerDAO):
        c = Customer.new("Carol", "carol@example.com")
        await customer_dao.create(c)
        await customer_dao.deactivate(c.id)

        result = await customer_dao.get_by_id(c.id)
        assert result is not None
        assert result.is_active is False

    async def test_reactivate(self, customer_dao: CustomerDAO):
        c = Customer.new("Dave", "dave@example.com")
        await customer_dao.create(c)
        await customer_dao.deactivate(c.id)
        await customer_dao.reactivate(c.id)

        result = await customer_dao.get_by_id(c.id)
        assert result is not None
        assert result.is_active is True

    async def test_get_by_email_finds_inactive(self, customer_dao: CustomerDAO):
        c = Customer.new("Eve", "eve@example.com")
        await customer_dao.create(c)
        await customer_dao.deactivate(c.id)

        result = await customer_dao.get_by_email("eve@example.com")
        assert result is not None
        assert result.is_active is False
