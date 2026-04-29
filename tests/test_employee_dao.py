from __future__ import annotations


from booking_agent.domain.employees.dao import EmployeeDAO
from booking_agent.domain.employees.models import Employee
from booking_agent.domain.services.models import Service
from booking_agent.domain.services.dao import ServiceDAO


class TestEmployeeDAO:
    async def test_create_and_get_by_id(self, employee_dao: EmployeeDAO):
        emp = Employee.new("Alice", "alice@example.com", "+60111111111")
        await employee_dao.create(emp)
        result = await employee_dao.get_by_id(emp.id)
        assert result is not None
        assert result.name == "Alice"
        assert result.email == "alice@example.com"

    async def test_get_by_email(self, employee_dao: EmployeeDAO):
        emp = Employee.new("Bob", "bob@example.com")
        await employee_dao.create(emp)
        result = await employee_dao.get_by_email("bob@example.com")
        assert result is not None
        assert result.id == emp.id

    async def test_get_by_unknown_email_returns_none(self, employee_dao: EmployeeDAO):
        result = await employee_dao.get_by_email("nobody@example.com")
        assert result is None

    async def test_list_all_excludes_inactive_by_default(
        self, employee_dao: EmployeeDAO
    ):
        active = Employee.new("Active", "active@example.com")
        inactive = Employee.new("Inactive", "inactive@example.com")
        await employee_dao.create(active)
        await employee_dao.create(inactive)
        await employee_dao.deactivate(inactive.id)
        results = await employee_dao.list_all()
        ids = [e.id for e in results]
        assert active.id in ids
        assert inactive.id not in ids

    async def test_list_all_with_inactive(self, employee_dao: EmployeeDAO):
        e1 = Employee.new("Zara", "zara@example.com")
        e2 = Employee.new("Alice", "alice@example.com")
        await employee_dao.create(e1)
        await employee_dao.create(e2)
        await employee_dao.deactivate(e1.id)
        results = await employee_dao.list_all(include_inactive=True)
        assert len(results) == 2

    async def test_update(self, employee_dao: EmployeeDAO):
        emp = Employee.new("Old Name", "emp@example.com")
        await employee_dao.create(emp)
        emp.name = "New Name"
        await employee_dao.update(emp)
        result = await employee_dao.get_by_id(emp.id)
        assert result is not None
        assert result.name == "New Name"

    async def test_deactivate_retains_record(self, employee_dao: EmployeeDAO):
        emp = Employee.new("Temp", "temp@example.com")
        await employee_dao.create(emp)
        assert await employee_dao.deactivate(emp.id) is True
        result = await employee_dao.get_by_id(emp.id)
        assert result is not None
        assert result.is_active is False

    async def test_deactivate_unknown_returns_false(self, employee_dao: EmployeeDAO):
        assert await employee_dao.deactivate("nonexistent") is False

    async def test_reactivate(self, employee_dao: EmployeeDAO):
        emp = Employee.new("Revived", "revived@example.com")
        await employee_dao.create(emp)
        await employee_dao.deactivate(emp.id)
        assert await employee_dao.reactivate(emp.id) is True
        result = await employee_dao.get_by_id(emp.id)
        assert result is not None
        assert result.is_active is True

    async def test_assign_and_list_services(
        self, employee_dao: EmployeeDAO, service_dao: ServiceDAO
    ):
        emp = Employee.new("Carol", "carol@example.com")
        svc = Service.new("Haircut", duration_minutes=30)
        await employee_dao.create(emp)
        await service_dao.create(svc)

        await employee_dao.assign_service(emp.id, svc.id)
        service_ids = await employee_dao.list_services(emp.id)
        assert svc.id in service_ids

    async def test_assign_service_idempotent(
        self, employee_dao: EmployeeDAO, service_dao: ServiceDAO
    ):
        emp = Employee.new("Dave", "dave@example.com")
        svc = Service.new("Massage", duration_minutes=60)
        await employee_dao.create(emp)
        await service_dao.create(svc)

        await employee_dao.assign_service(emp.id, svc.id)
        await employee_dao.assign_service(emp.id, svc.id)  # should not raise
        service_ids = await employee_dao.list_services(emp.id)
        assert service_ids.count(svc.id) == 1

    async def test_unassign_service(
        self, employee_dao: EmployeeDAO, service_dao: ServiceDAO
    ):
        emp = Employee.new("Eve", "eve@example.com")
        svc = Service.new("Facial", duration_minutes=45)
        await employee_dao.create(emp)
        await service_dao.create(svc)
        await employee_dao.assign_service(emp.id, svc.id)
        await employee_dao.unassign_service(emp.id, svc.id)
        service_ids = await employee_dao.list_services(emp.id)
        assert svc.id not in service_ids

    async def test_list_capable_employees(
        self, employee_dao: EmployeeDAO, service_dao: ServiceDAO
    ):
        e1 = Employee.new("Alice", "alice2@example.com")
        e2 = Employee.new("Bob", "bob2@example.com")
        svc = Service.new("Coloring", duration_minutes=90)
        await employee_dao.create(e1)
        await employee_dao.create(e2)
        await service_dao.create(svc)
        await employee_dao.assign_service(e1.id, svc.id)
        await employee_dao.assign_service(e2.id, svc.id)

        results = await employee_dao.list_capable_employees(svc.id)
        ids = [r.id for r in results]
        assert e1.id in ids
        assert e2.id in ids
