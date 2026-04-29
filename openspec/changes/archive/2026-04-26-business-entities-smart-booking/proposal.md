## Why

The booking system currently treats appointments as generic time blocks with no concept of who is providing the service, who is receiving it, or what service is being delivered. This makes it impossible to handle real-world booking scenarios: a customer wants a specific service, and the system needs to find which employees can deliver it and when they are available. Without employee, customer, and service entities, the system cannot support multi-provider businesses (salons, clinics, consultancies).

## What Changes

- Add an **Employee/Personnel** entity with profile data (name, email, phone) and per-employee availability rules
- Add a **Customer** entity with profile data (name, email, phone) that persists across appointments
- Add a **Product/Service** entity representing what the business offers (name, description, duration)
- Add a many-to-many relationship between employees and services (employees are assigned to the services they can deliver)
- Modify the **Appointment** model to reference a specific employee, customer, and service
- Modify the availability/booking flow: when a customer requests a service, the system finds all employees capable of delivering it, checks their individual availability, and presents eligible employees with free time slots for the customer to choose from
- Add REST API endpoints and agent tool functions for managing employees, customers, and services
- **BREAKING**: Appointments now require an employee, customer, and service — existing appointment data without these references will need a migration strategy

## Capabilities

### New Capabilities
- `employee-management`: Employee/personnel entity with profile data, individual availability rules, and service capability assignments (many-to-many)
- `customer-management`: Customer entity with profile data (name, email, phone), lookup/reuse across appointments
- `service-catalog`: Product/service entity defining what the business offers (name, description, default duration), with employee capability assignments
- `smart-booking`: Capability-aware booking flow — given a service and date, find eligible employees, check their individual availability, present choices to the customer, then create an appointment referencing the selected employee, customer, and service

### Modified Capabilities
- `calendar-management`: Appointment conflict detection shifts from business-level (any confirmed appointment) to employee-level (only the selected employee's confirmed appointments). Availability checking shifts from global rules to per-employee rules. Appointments gain required foreign keys to employee, customer, and service.
- `booking-service`: Service layer methods gain employee/customer/service parameters. New methods for smart booking (find eligible employees, check per-employee availability, present choices).
- `data-persistence`: New tables for employees, customers, services, and employee↔service assignments. Appointments table gains employee_id, customer_id, service_id columns. Migration required.
- `http-api`: New REST endpoints for CRUD on employees, customers, services. Modified appointment endpoints accept employee/customer/service references. New smart-booking endpoint.
- `api-request-response-models`: New DTOs for employee, customer, service entities. Modified appointment DTOs include employee, customer, and service fields.

## Impact

- **Database**: 3 new tables (employees, customers, services), 1 junction table (employee_services), 3 new foreign key columns on appointments. Alembic migration required. Existing appointment data needs a migration strategy for the new NOT NULL columns.
- **Domain layer**: New `domain/employees/`, `domain/customers/`, `domain/services/` packages with models, DAOs, and services
- **API layer**: New route files for employees, customers, services; modified appointment routes
- **Agent tools**: New tool functions for managing employees/customers/services; modified booking tools for smart booking
- **Tests**: New test suites for all new domain packages; existing tests need updates for new appointment schema
