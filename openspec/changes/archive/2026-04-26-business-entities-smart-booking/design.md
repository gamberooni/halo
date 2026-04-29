## Context

The booking agent currently supports a single-provider model: one business, one set of global availability rules, and appointments that are generic time blocks with no connection to who provides or receives a service. The domain layer follows a routes → service → DAO pattern with three packages: `domain/appointments/`, `domain/availability/`, and `infrastructure/` (ORM + database).

This change introduces three new entities (employee, customer, service) and transforms the booking flow from "pick a free slot" to "pick a service → see eligible employees with free slots → choose one."

## Goals / Non-Goals

**Goals:**
- Full CRUD for employees, customers, and services via REST API and agent tools
- Per-employee availability rules (replace global rules for booking purposes)
- Many-to-many employee↔service capability assignments
- Smart booking: service + date → eligible employees with free slots → customer picks → appointment created
- Appointments reference a specific employee, customer, and service
- Reuse existing domain/infrastructure patterns (BaseModel domain models, DAO with session injection, BaseEntityMixin ORM)

**Non-Goals:**
- Authentication or authorization (employees, customers are not login identities)
- Customer self-service portal
- Multi-tenant / multi-business support
- Service variants (e.g., "haircut — 30 min" vs "haircut — 60 min")
- Recurring appointments
- Payment or billing integration
- Notifications (email/SMS confirmations)

## Decisions

### D1: Availability rules become per-employee, global rules remain as fallback

**Decision:** Each employee has their own set of availability rules. The existing global `availability_rules` table gains an optional `employee_id` column. When checking an employee's availability, the system uses that employee's rules. If an employee has no rules, the global rules (where `employee_id IS NULL`) serve as the default.

**Rationale:** Per-employee rules are essential for multi-provider businesses (different working hours). Keeping global rules as a fallback avoids requiring every employee to have rules configured manually.

**Alternative considered:** Separate `employee_availability_rules` table. Rejected — it would duplicate the exact same schema as `availability_rules` and complicate the "fallback to global" logic.

### D2: Employee↔Service via junction table with no extra attributes

**Decision:** A simple junction table `employee_services` with columns `(employee_id, service_id)` and a composite primary key. No "proficiency level" or "custom duration" attributes.

**Rationale:** The proposal specifies many-to-many assignment with no extra metadata. A bare junction table is the simplest correct design. If proficiency or custom durations are needed later, columns can be added to this table.

### D3: Service has a default duration, appointments derive end_time from it

**Decision:** The `Service` model has a `duration_minutes: int` field. When creating an appointment via smart booking, `end_time` is computed as `start_time + duration_minutes`. The caller can override this if needed (e.g., a longer appointment).

**Rationale:** Most appointment durations are dictated by the service. Computing it reduces user input errors and simplifies the booking flow. Overridable for flexibility.

### D4: Appointments table gains three nullable FK columns with a phased migration

**Decision:** The `appointments` table gains `employee_id`, `customer_id`, and `service_id` columns as **nullable** in the first migration. A follow-up migration can make them NOT NULL once all existing data is backfilled or old records are archived. The domain model marks them as required — the nullable DB column is a migration convenience only.

**Rationale:** Making them NOT NULL immediately would break existing data and all current tests. Nullable at the DB level + required at the application level is a standard phased migration strategy.

### D5: AvailabilityRule gains optional employee_id FK

**Decision:** The `availability_rules` table gains an `employee_id` column (nullable FK to `employees`). Rules with `employee_id IS NULL` are global defaults. Rules with a specific `employee_id` override the global rules for that employee on that day.

**Rationale:** Reuses the existing table and DAO. The `AvailabilityService.check_slots()` method gains an optional `employee_id` parameter — when provided, it queries only that employee's rules (falling back to global if none exist).

**Alternative considered:** Separate `EmployeeAvailabilityRule` table. Rejected — same schema, more tables, harder fallback logic.

### D6: Smart booking as a dedicated service method, not a route-level orchestration

**Decision:** A new `SmartBookingService.find_available_employees(service_id, date)` method handles the full flow: look up the service → find employees assigned to it → for each employee, check their availability → return a list of `(employee, free_slots)` pairs. Route handlers and agent tools call this single method.

**Rationale:** The smart booking flow involves three domain packages (services, employees, availability). Encapsulating it in a dedicated service keeps route handlers thin and makes it reusable across the HTTP API and agent tools.

### D7: New domain packages follow existing structure

**Decision:** Three new packages under `domain/`, each following the established pattern:

```
domain/
  employees/
    models.py    ← Employee(BaseModel)
    dao.py       ← EmployeeDAO(session: AsyncSession)
    service.py   ← EmployeeService(session: AsyncSession)
  customers/
    models.py    ← Customer(BaseModel)
    dao.py       ← CustomerDAO(session: AsyncSession)
    service.py   ← CustomerService(session: AsyncSession)
  services/
    models.py    ← Service(BaseModel)
    dao.py       ← ServiceDAO(session: AsyncSession)
    service.py   ← ServiceService(session: AsyncSession)
```

**Rationale:** Consistency with the existing `appointments/` and `availability/` packages. Each package is self-contained.

### D8: Customer lookup by email before creation

**Decision:** When creating an appointment for a customer, the system first checks if a customer with that email already exists. If yes, reuse the existing record. If no, create a new one. This is handled in the smart booking service, not at the DAO level.

**Rationale:** Prevents duplicate customer records. Email is the natural unique identifier.

## Module layout

```
src/booking_agent/
├── domain/
│   ├── appointments/          # MODIFIED — models gain employee_id, customer_id, service_id
│   ├── availability/          # MODIFIED — AvailabilityRule gains employee_id; service checks per-employee
│   ├── employees/             # NEW
│   │   ├── models.py          # Employee(BaseModel) with name, email, phone
│   │   ├── dao.py             # EmployeeDAO(session)
│   │   └── service.py         # EmployeeService(session)
│   ├── customers/             # NEW
│   │   ├── models.py          # Customer(BaseModel) with name, email, phone
│   │   ├── dao.py             # CustomerDAO(session)
│   │   └── service.py         # CustomerService(session)
│   ├── services/              # NEW
│   │   ├── models.py          # Service(BaseModel) with name, description, duration_minutes
│   │   ├── dao.py             # ServiceDAO(session)
│   │   └── service.py         # ServiceService(session)
│   └── smart_booking/         # NEW
│       └── service.py         # SmartBookingService(session) — orchestrates the flow
├── infrastructure/
│   ├── orm.py                 # MODIFIED — new ORM classes + junction table + FK columns
│   ├── mixin.py               # unchanged
│   └── database.py            # unchanged
├── api/
│   ├── models/                # MODIFIED + new DTOs
│   ├── routes/                # MODIFIED + new route files
│   └── deps.py                # MODIFIED — new service dependencies
└── agent.py                   # MODIFIED — new tool functions
```

## Database schema changes

```sql
-- New tables
CREATE TABLE employees (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT
);

CREATE TABLE customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT
);

CREATE TABLE services (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    duration_minutes INTEGER NOT NULL
);

CREATE TABLE employee_services (
    employee_id TEXT NOT NULL REFERENCES employees(id),
    service_id TEXT NOT NULL REFERENCES services(id),
    PRIMARY KEY (employee_id, service_id)
);

-- Modified tables
ALTER TABLE appointments ADD COLUMN employee_id TEXT REFERENCES employees(id);
ALTER TABLE appointments ADD COLUMN customer_id TEXT REFERENCES customers(id);
ALTER TABLE appointments ADD COLUMN service_id TEXT REFERENCES services(id);

ALTER TABLE availability_rules ADD COLUMN employee_id TEXT REFERENCES employees(id);
```

## Risks / Trade-offs

- **Breaking change for existing appointments** → Mitigated by nullable FK columns. Old data works; new code paths require the fields. A follow-up migration can enforce NOT NULL.
- **Performance of smart booking query** → For each eligible employee, we run an availability check. With N employees capable of a service, this is N availability queries. Acceptable for small-to-medium businesses (<50 employees). For larger scales, a batched SQL query or cached availability would be needed.
- **Global vs per-employee availability rules coexistence** → The fallback logic (employee rules → global rules) adds complexity to `AvailabilityService`. Mitigated by keeping the logic in one place and testing the fallback thoroughly.
- **Customer deduplication by email** → Email as unique identifier assumes customers use the same email. If a customer uses different emails, duplicates will be created. Acceptable for v1.

## Migration Plan

1. Add new tables (employees, customers, services, employee_services) — no existing data affected
2. Add nullable FK columns to appointments and availability_rules
3. Deploy application code that uses the new entities
4. Seed initial data: create employees, customers, services from existing appointment data (manual or scripted)
5. Follow-up migration: make FK columns NOT NULL once data is backfilled
6. Rollback: drop new columns and tables; application code reverts to previous version

## Open Questions

- Should the `title` field on `Appointment` be removed or made optional now that the service name carries that information? Or keep it as a free-form override?
- Should employees have an "active/inactive" status for soft-deactivation, or is deletion sufficient?
- Should the junction table support a custom duration per employee per service (e.g., one stylist takes 45 min for a haircut, another takes 30 min)?
