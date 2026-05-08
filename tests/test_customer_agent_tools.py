from __future__ import annotations

from unittest.mock import MagicMock

from zoneinfo import ZoneInfo

from halo.agent.tools.customers import search_customers
from halo.deps import BookingDeps
from halo.domain.customers.models import Customer


class TestSearchCustomersTool:
    async def test_single_match_by_name(self, session, customer_dao):
        c1 = Customer.new("John Smith", "john@example.com", phone="5551234")
        await customer_dao.create(c1)

        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await search_customers(ctx, "John")
        assert c1.name in result
        assert c1.email in result

    async def test_single_match_by_email(self, session, customer_dao):
        c1 = Customer.new("Alice", "alice@example.com")
        await customer_dao.create(c1)

        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await search_customers(ctx, "alice@example.com")
        assert c1.name in result

    async def test_multiple_matches_returns_disambiguation(self, session, customer_dao):
        c1 = Customer.new("John Smith", "john.smith@example.com")
        c2 = Customer.new("John Doe", "john.doe@example.com")
        await customer_dao.create(c1)
        await customer_dao.create(c2)

        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await search_customers(ctx, "John")
        assert "2 customers" in result
        assert c1.name in result
        assert c2.name in result
        assert c1.email in result
        assert c2.email in result

    async def test_no_match_returns_not_found(self, session, customer_dao):
        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await search_customers(ctx, "Zaphod")
        assert "No customers found" in result

    async def test_search_by_phone(self, session, customer_dao):
        c1 = Customer.new("Bob", "bob@example.com", phone="9998887777")
        await customer_dao.create(c1)

        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await search_customers(ctx, "9998887777")
        assert c1.name in result

    async def test_includes_ids_in_data_section(self, session, customer_dao):
        c1 = Customer.new("Sam", "sam@example.com")
        await customer_dao.create(c1)

        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await search_customers(ctx, "sam@example.com")
        assert "[DATA]" in result
        assert c1.id in result
