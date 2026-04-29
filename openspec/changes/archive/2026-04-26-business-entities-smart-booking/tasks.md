## 1. Database & ORM

- [x] 1.1 Add `Employee`, `Customer`, `Service` ORM classes to `infrastructure/orm.py` using `BaseEntityMixin`; `Customer` ORM gains `notes` (nullable) and `is_active` (boolean, NOT NULL, server_default=true); add `EmployeeService` junction table ORM class (no mixin)
- [x] 1.2 Add `employee_id` nullable FK to `AvailabilityRule` ORM class
- [x] 1.3 Add `employee_id`, `customer_id`, `service_id` nullable FK columns to `Appointment` ORM class
- [x] 1.4 Generate Alembic migration: `make db-migrate MSG="add employee customer service entities"`
- [x] 1.5 Apply migration: `make db-upgrade` and verify all tables and columns exist

## 2. Domain Models

- [x] 2.1 Create `domain/employees/models.py` — `Employee(BaseModel)` with `id`, `name`, `email`, `phone`, `created_at`, `updated_at`; `new()` classmethod; `to_orm()` method
- [x] 2.2 Create `domain/customers/models.py` — `Customer(BaseModel)` with `id`, `name`, `email`, `phone`, `notes: str | None`, `is_active: bool = True`, `created_at`, `updated_at`; `new(name, email, phone, notes)` classmethod; `to_orm()` method
- [x] 2.3 Create `domain/services/models.py` — `Service(BaseModel)` with `id`, `name`, `description`, `duration_minutes` (validated > 0), `created_at`, `updated_at`; `new()` and `to_orm()`
- [x] 2.4 Create `domain/smart_booking/models.py` — `EmployeeAvailability(BaseModel)` with `employee: Employee` and `slots: list[TimeSlot]`
- [x] 2.5 Update `domain/appointments/models.py` — add optional `employee_id`, `customer_id`, `service_id` fields to `Appointment`

## 3. DAOs

- [x] 3.1 Create `domain/employees/__init__.py` and `domain/employees/dao.py` — `EmployeeDAO(@dataclass, session)` with `create`, `get_by_id`, `get_by_email`, `list_all`, `update`, `delete`, `assign_service`, `unassign_service`, `list_services`, `list_capable_employees`
- [x] 3.2 Create `domain/customers/__init__.py` and `domain/customers/dao.py` — `CustomerDAO(@dataclass, session)` with `create`, `get_by_id`, `get_by_email`, `list_all(include_inactive=False)`, `update`, `deactivate`, `reactivate` (no hard-delete)
- [x] 3.3 Create `domain/services/__init__.py` and `domain/services/dao.py` — `ServiceDAO(@dataclass, session)` with `create`, `get_by_id`, `list_all`, `update`, `delete`
- [x] 3.4 Update `domain/appointments/dao.py` — `list_confirmed_in_range` accepts optional `employee_id` to scope conflict queries; `_from_row` reads new FK fields
- [x] 3.5 Update `domain/availability/dao.py` — `get_by_day_of_week` accepts optional `employee_id`; add `get_employee_rules(employee_id, day_of_week)` and `get_global_rules(day_of_week)` helpers

## 4. Services

- [x] 4.1 Create `domain/employees/service.py` — `EmployeeService(@dataclass, session)` with `create`, `get`, `list`, `update`, `delete`; raises `ValueError` for not-found
- [x] 4.2 Create `domain/customers/service.py` — `CustomerService(@dataclass, session)` with `create(name, email, phone, notes)`, `get_or_create(name, email, phone, notes)`, `get`, `list(include_inactive=False)`, `update(customer_id, name, email, phone, notes)`, `deactivate`, `reactivate`
- [x] 4.3 Create `domain/services/service.py` — `ServiceService(@dataclass, session)` with `create`, `get`, `list`, `update`, `delete`
- [x] 4.4 Create `domain/smart_booking/__init__.py` and `domain/smart_booking/service.py` — `SmartBookingService(@dataclass, session)` with `find_available_employees(service_id, date)` and `book(service_id, employee_id, customer_email, customer_name, customer_phone, start_time, dry_run)`
- [x] 4.5 Update `domain/appointments/service.py` — `create()` accepts optional `employee_id`, `customer_id`, `service_id`; scopes conflict detection to employee when `employee_id` is set
- [x] 4.6 Update `domain/availability/service.py` — `check_slots(date, employee_id=None)` uses per-employee rules falling back to global; pass `employee_id` through to DAO queries

## 5. BookingDeps & Agent

- [x] 5.1 Update `deps.py` — add `smart_booking: SmartBookingService` field to `BookingDeps`
- [x] 5.2 Update `cli/main.py` — construct `SmartBookingService(session=session)` and pass to `BookingDeps`
- [x] 5.3 Add agent tool `_find_available_employees(ctx, service_id, date)` to `agent.py` — calls `ctx.deps.smart_booking.find_available_employees()` and formats results
- [x] 5.4 Add agent tool `_book_appointment(ctx, service_id, employee_id, customer_email, customer_name, customer_phone, start_time)` to `agent.py` — calls `ctx.deps.smart_booking.book()`
- [x] 5.5 Add agent tools `_create_employee`, `_list_employees`, `_create_service`, `_list_services` to `agent.py` for managing catalog data
- [x] 5.6 Register all new tools in `create_agent()` and update system instructions with new capabilities

## 6. API DTOs

- [x] 6.1 Create `api/models/employees.py` — `EmployeeCreate`, `EmployeeUpdate`, `EmployeeOut` (includes `service_ids: list[str]`) with `from_domain`
- [x] 6.2 Create `api/models/customers.py` — `CustomerCreate` (name, email, phone, notes), `CustomerUpdate` (all optional incl. notes), `CustomerOut` (all fields + `is_active` + timestamps) with `from_domain`
- [x] 6.3 Create `api/models/services.py` — `ServiceCreate` (validates `duration_minutes > 0`), `ServiceUpdate`, `ServiceOut` with `from_domain`
- [x] 6.4 Create `api/models/smart_booking.py` — `EmployeeAvailabilityOut` with `employee: EmployeeOut` and `slots: list[SlotOut]`; `from_domain` classmethod
- [x] 6.5 Update `api/models/appointments.py` — add optional `employee_id`, `customer_id`, `service_id` to `AppointmentCreate`; add same fields to `AppointmentOut`

## 7. API Routes & Dependencies

- [x] 7.1 Update `api/deps.py` — add `get_employee_service`, `get_customer_service`, `get_service_service`, `get_smart_booking_service` dependency functions
- [x] 7.2 Create `api/routes/employees.py` — `GET/POST /employees`, `GET/PATCH/DELETE /employees/{id}`, `POST/DELETE /employees/{id}/services/{service_id}`
- [x] 7.3 Create `api/routes/customers.py` — `GET/POST /customers`, `GET/PATCH /customers/{id}`, `DELETE /customers/{id}` (soft-deactivates, returns 200 with updated record); add `POST /customers/{id}/reactivate`
- [x] 7.4 Create `api/routes/services.py` — `GET/POST /services`, `GET/PATCH/DELETE /services/{id}`
- [x] 7.5 Create `api/routes/smart_booking.py` — `GET /bookings/available?service_id=&date=`
- [x] 7.6 Update `api/routes/appointments.py` — forward optional `employee_id`, `customer_id`, `service_id` from request body to `AppointmentService.create()`
- [x] 7.7 Register all new routers in `api/app.py`

## 8. Tests

- [x] 8.1 Create `tests/test_employee_dao.py` — CRUD + service assignment tests for `EmployeeDAO`
- [x] 8.2 Create `tests/test_customer_dao.py` — CRUD + `get_by_email`, `list_all` active/inactive filtering, `deactivate`/`reactivate` behaviour (record retained after deactivation)
- [x] 8.3 Create `tests/test_service_dao.py` — CRUD tests for `ServiceDAO`
- [x] 8.4 Create `tests/test_smart_booking.py` — `find_available_employees` (multiple employees, no availability, with conflicts) + `book` (success, conflict, employee not assigned)
- [x] 8.5 Update `tests/test_dao.py` — update `TestAppointmentDAO` to handle nullable FK columns; add test for employee-scoped conflict detection
- [x] 8.6 Update `tests/test_services.py` — update `AppointmentService` tests for employee-scoped conflict; update `AvailabilityService` tests for per-employee availability with fallback
- [x] 8.7 Create `tests/integration/test_employees_api.py` — employee CRUD + service assignment endpoints
- [x] 8.8 Create `tests/integration/test_customers_api.py` — customer CRUD + duplicate email 409
- [x] 8.9 Create `tests/integration/test_services_api.py` — service CRUD + zero duration 422
- [x] 8.10 Create `tests/integration/test_smart_booking_api.py` — `GET /bookings/available` with eligible employees, unknown service 404
- [x] 8.11 Update `tests/conftest.py` — add `employee_dao`, `customer_dao`, `service_dao`, `smart_booking_svc` fixtures; update `booking_svc` and `avail_svc` fixtures if signature changed
- [x] 8.12 Run `make test` and confirm all tests pass

## 9. Final Verification

- [x] 9.1 Run `make db-migrate MSG="make appointment fks not null"` as follow-up migration once all tests pass with non-null data (optional, post-implementation decision)
- [x] 9.2 Seed test data: at least one employee, one customer, one service, one assignment via `make seed` or a new seed command
- [x] 9.3 Smoke test `GET /bookings/available` end-to-end via `make serve` and curl/browser
