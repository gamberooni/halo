from __future__ import annotations

from unittest.mock import MagicMock

from zoneinfo import ZoneInfo

from halo.agent.tools.customers import flag_duplicate, search_customers
from halo.deps import BookingDeps
from halo.domain.customers.models import Customer
from halo.domain.customers.suggestion_store import SuggestionStore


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

        result = await search_customers(ctx, "john")
        assert "John Smith" in result
        assert "john@example.com" in result
        assert "[DATA]" in result
        assert c1.id in result

    async def test_multiple_matches_by_name(self, session, customer_dao):
        c1 = Customer.new("John Smith", "john.s@example.com")
        c2 = Customer.new("John Doe", "john.d@example.com")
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
        assert "John Smith" in result
        assert "John Doe" in result
        assert "[DATA]" in result

    async def test_no_match(self, session):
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

    async def test_match_by_email(self, session, customer_dao):
        c1 = Customer.new("Bob", "bob@example.com")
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

        result = await search_customers(ctx, "bob@example.com")
        assert "Bob" in result


class TestFlagDuplicateTool:
    def setup_method(self):
        SuggestionStore.reset()

    async def test_flag_duplicate_stores_suggestion(self, session, customer_dao):
        c1 = Customer.new("Alice", "alice@example.com")
        c2 = Customer.new("Alice Work", "alice.work@example.com")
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

        result = await flag_duplicate(ctx, c1.id, c2.id)
        assert "flagged" in result.lower() or "possible duplicates" in result.lower()

        suggestions = SuggestionStore.list_all()
        assert len(suggestions) == 1
        assert suggestions[0].customer_id == c1.id
        assert suggestions[0].suspected_customer_id == c2.id
        assert suggestions[0].source == "agent-conversation"

    async def test_flag_duplicate_not_found(self, session):
        deps = BookingDeps(
            booking=MagicMock(),
            availability=MagicMock(),
            smart_booking=MagicMock(),
            session=session,
            timezone=ZoneInfo("Asia/Kuala_Lumpur"),
        )
        ctx = MagicMock()
        ctx.deps = deps

        result = await flag_duplicate(ctx, "nonexistent", "also_nonexistent")
        assert "No customer found" in result
