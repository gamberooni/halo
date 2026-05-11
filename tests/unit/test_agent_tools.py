from __future__ import annotations

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from zoneinfo import ZoneInfo

from halo.agent.tools import availability, chat, customers, employees, services
from halo.agent.tools.booking import cancel_appointment
from halo.deps import BookingDeps


def _make_ctx(**deps_overrides: object) -> MagicMock:
    ctx = MagicMock()
    ctx.deps = MagicMock(spec=BookingDeps)
    ctx.deps.timezone = ZoneInfo("Asia/Kuala_Lumpur")
    ctx.deps.session = AsyncMock()
    ctx.deps.outlet_id = None
    ctx.deps.conversation_id = None
    ctx.deps.dry_run = False
    ctx.deps.pending_confirmation = True
    for k, v in deps_overrides.items():
        setattr(ctx.deps, k, v)
    return ctx


def _obj(**attrs: object) -> MagicMock:
    """Create a mock with explicit attributes (avoids MagicMock's special 'name' kwarg)."""
    m = MagicMock()
    for k, v in attrs.items():
        setattr(m, k, v)
    return m


class TestEscalateToHuman:
    async def test_escalate_to_human(self) -> None:
        ctx = _make_ctx()
        result = await chat.escalate_to_human(ctx, "customer requested")
        assert result == "ESCALATE_TO_HUMAN:customer requested"


class TestCheckAvailability:
    async def test_no_slots_returns_info(self) -> None:
        ctx = _make_ctx()
        ctx.deps.availability = MagicMock()
        ctx.deps.availability.check_slots = AsyncMock(return_value=[])

        result = await availability.check_availability(ctx, "2026-05-10")
        assert "No availability configured" in result

    async def test_returns_slots(self) -> None:
        ctx = _make_ctx()
        ctx.deps.availability = MagicMock()
        dt = datetime(2026, 5, 10, 9, 0, tzinfo=ZoneInfo("Asia/Kuala_Lumpur"))
        slot = _obj(start=dt, end=dt.replace(hour=10))
        ctx.deps.availability.check_slots = AsyncMock(return_value=[slot])

        result = await availability.check_availability(ctx, "2026-05-10")
        assert "Sunday, May 10" in result
        assert "09:00" in result
        assert "10:00" in result


class TestGetAvailabilityRules:
    async def test_no_rules(self) -> None:
        ctx = _make_ctx()
        ctx.deps.availability = MagicMock()
        ctx.deps.availability.list_rules = AsyncMock(return_value=[])

        result = await availability.get_availability_rules(ctx)
        assert result == "No availability rules configured."

    async def test_returns_rules(self) -> None:
        ctx = _make_ctx()
        ctx.deps.availability = MagicMock()
        rule = _obj(day_of_week=0, start_time="09:00", end_time="17:00")
        ctx.deps.availability.list_rules = AsyncMock(return_value=[rule])

        result = await availability.get_availability_rules(ctx)
        assert "Monday" in result
        assert "09:00" in result
        assert "17:00" in result


class TestCreateService:
    async def test_creates_service(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.create = AsyncMock()
        mock_svc.create.return_value = _obj(id="svc-123", name="Massage", duration_minutes=60)

        with patch("halo.domain.services.service.ServiceService", return_value=mock_svc):
            result = await services.create_service(ctx, "Massage", 60)

        assert "Service created: Massage" in result
        assert "service_id: svc-123" in result

    async def test_value_error_becomes_friendly(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.create = AsyncMock(side_effect=ValueError("Name already exists"))

        with patch("halo.domain.services.service.ServiceService", return_value=mock_svc):
            result = await services.create_service(ctx, "Massage", 60)

        assert "already exists" in result.lower()


class TestListServices:
    async def test_no_services(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.list = AsyncMock(return_value=[])

        with patch("halo.domain.services.service.ServiceService", return_value=mock_svc):
            result = await services.list_services(ctx)

        assert result == "No services configured."

    async def test_lists_services(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.list = AsyncMock()
        mock_svc.list.return_value = [
            _obj(id="s1", name="Massage", duration_minutes=60, description="Relaxing"),
            _obj(id="s2", name="Facial", duration_minutes=45, description=None),
        ]

        with patch("halo.domain.services.service.ServiceService", return_value=mock_svc):
            result = await services.list_services(ctx)

        assert "Massage" in result
        assert "Facial" in result
        assert "service_id: s1" in result
        assert "service_id: s2" in result
        assert "[INTERNAL DATA]" in result


class TestSearchService:
    async def test_no_match(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.search_by_name = AsyncMock(return_value=[])

        with patch("halo.domain.services.service.ServiceService", return_value=mock_svc):
            result = await services.search_service(ctx, "xyz")

        assert "No active services matching" in result

    async def test_finds_match(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.search_by_name = AsyncMock()
        mock_svc.search_by_name.return_value = [
            _obj(id="s1", name="Deep Tissue", duration_minutes=90, description=None)
        ]

        with patch("halo.domain.services.service.ServiceService", return_value=mock_svc):
            result = await services.search_service(ctx, "deep")

        assert "Deep Tissue" in result
        assert "service_id: s1" in result


class TestSearchCustomers:
    async def test_no_match(self) -> None:
        ctx = _make_ctx()
        mock_dao = MagicMock()
        mock_dao.search_by_name = AsyncMock(return_value=[])
        mock_dao.search_by_phone = AsyncMock(return_value=[])
        mock_dao.get_by_email = AsyncMock(return_value=None)

        with patch("halo.domain.customers.service.CustomerDAO", return_value=mock_dao):
            result = await customers.search_customers(ctx, "nobody")

        assert "No customers found" in result

    async def test_single_match(self) -> None:
        ctx = _make_ctx()
        mock_dao = MagicMock()
        mock_customer = _obj(id="c1", name="John", email="john@test.com", phone="1234")
        mock_dao.search_by_name = AsyncMock(return_value=[mock_customer])
        mock_dao.search_by_phone = AsyncMock(return_value=[])
        mock_dao.get_by_email = AsyncMock(return_value=None)

        with patch("halo.domain.customers.service.CustomerDAO", return_value=mock_dao):
            result = await customers.search_customers(ctx, "john")

        assert "Found customer: John" in result
        assert "id: c1" in result

    async def test_multiple_matches_deduplicates(self) -> None:
        ctx = _make_ctx()
        mock_dao = MagicMock()
        c1 = _obj(id="c1", name="John", email="john@test.com", phone="1234")
        c2 = _obj(id="c2", name="Jane", email="jane@test.com", phone="5678")
        mock_dao.search_by_name = AsyncMock(return_value=[c1, c2])
        mock_dao.search_by_phone = AsyncMock(return_value=[c1])
        mock_dao.get_by_email = AsyncMock(return_value=c1)

        with patch("halo.domain.customers.service.CustomerDAO", return_value=mock_dao):
            result = await customers.search_customers(ctx, "john")

        assert "Found 2 customers" in result


class TestCreateEmployee:
    async def test_creates_employee(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.create = AsyncMock()
        mock_svc.create.return_value = _obj(id="emp-1", name="Alice")

        with patch("halo.domain.employees.service.EmployeeService", return_value=mock_svc):
            result = await employees.create_employee(ctx, "Alice", "alice@test.com")

        assert "Employee created: Alice" in result
        assert "employee_id: emp-1" in result

    async def test_value_error_becomes_friendly(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.create = AsyncMock(side_effect=ValueError("Email already taken"))

        with patch("halo.domain.employees.service.EmployeeService", return_value=mock_svc):
            result = await employees.create_employee(ctx, "Alice", "alice@test.com")

        assert "already taken" in result.lower()


class TestListEmployees:
    async def test_no_employees(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.list = AsyncMock(return_value=[])

        with patch("halo.domain.employees.service.EmployeeService", return_value=mock_svc):
            result = await employees.list_employees(ctx)

        assert result == "No employees configured."

    async def test_lists_employees(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.list = AsyncMock()
        mock_svc.list.return_value = [
            _obj(id="e1", name="Alice", email="alice@test.com"),
            _obj(id="e2", name="Bob", email="bob@test.com"),
        ]

        with patch("halo.domain.employees.service.EmployeeService", return_value=mock_svc):
            result = await employees.list_employees(ctx)

        assert "Alice" in result
        assert "Bob" in result
        assert "employee_id: e1" in result


class TestCancelAppointment:
    async def test_cancel_success(self) -> None:
        ctx = _make_ctx()
        ctx.deps.booking = MagicMock()
        mock_appt = _obj(
            title="Massage",
            start_time=datetime(2026, 5, 10, 14, 0),
            end_time=datetime(2026, 5, 10, 15, 30),
        )
        ctx.deps.booking.cancel = AsyncMock(return_value=mock_appt)

        result = await cancel_appointment(ctx, "appt-1")
        assert "Massage" in result
        assert "2pm" in result
        assert "3.30pm" in result
        assert "cancelled" in result.lower()

    async def test_cancel_not_found(self) -> None:
        ctx = _make_ctx()
        ctx.deps.booking = MagicMock()
        ctx.deps.booking.cancel = AsyncMock(side_effect=ValueError("Appointment not found"))

        result = await cancel_appointment(ctx, "appt-99")
        assert "could not be found" in result.lower()


class TestListOutlets:
    async def test_no_outlets(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.list_all = AsyncMock(return_value=[])

        with patch("halo.domain.outlets.service.OutletService", return_value=mock_svc):
            result = await chat.list_outlets(ctx)

        assert "No branches" in result

    async def test_lists_outlets(self) -> None:
        ctx = _make_ctx()
        mock_svc = MagicMock()
        mock_svc.list_all = AsyncMock()
        mock_svc.list_all.return_value = [
            _obj(id="o1", name="Downtown", address="123 Main St"),
            _obj(id="o2", name="Uptown", address="456 Oak Ave"),
        ]

        with patch("halo.domain.outlets.service.OutletService", return_value=mock_svc):
            result = await chat.list_outlets(ctx)

        assert "Downtown" in result
        assert "123 Main St" in result
        assert "Uptown" in result
        assert "outlet_id=o1" in result


class TestSetOutlet:
    async def test_no_conversation(self) -> None:
        ctx = _make_ctx()
        result = await chat.set_outlet(ctx, "o1")
        assert "no active conversation" in result.lower()

    async def test_outlet_not_found(self) -> None:
        ctx = _make_ctx(conversation_id="conv-1")
        mock_svc = MagicMock()
        mock_svc.get = AsyncMock(side_effect=ValueError)

        with patch("halo.domain.outlets.service.OutletService", return_value=mock_svc):
            result = await chat.set_outlet(ctx, "o99")

        assert "Branch not found" in result

    async def test_sets_outlet(self) -> None:
        ctx = _make_ctx(conversation_id="conv-1")
        mock_outlet_svc = MagicMock()
        mock_outlet_svc.get = AsyncMock()
        mock_outlet_svc.get.return_value = _obj(id="o1", name="Downtown")

        mock_chat_svc = MagicMock()
        mock_chat_svc.set_outlet = AsyncMock()

        def outlet_factory(session=None):
            return mock_outlet_svc

        def chat_factory(session=None):
            return mock_chat_svc

        with (
            patch("halo.domain.outlets.service.OutletService", side_effect=outlet_factory),
            patch("halo.domain.chat.service.ChatService", side_effect=chat_factory),
        ):
            result = await chat.set_outlet(ctx, "o1")

        assert "Downtown" in result
        assert ctx.deps.outlet_id == "o1"
        mock_chat_svc.set_outlet.assert_awaited_once_with("conv-1", "o1")
