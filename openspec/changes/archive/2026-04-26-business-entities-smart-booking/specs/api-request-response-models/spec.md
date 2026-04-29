## MODIFIED Requirements

### Requirement: New request models for employee, customer, service creation and update
The system SHALL define in `booking_agent.api.models`:

- `EmployeeCreate(BaseModel)`: `name: str`, `email: str`, `phone: str | None = None`
- `EmployeeUpdate(BaseModel)`: all fields optional
- `EmployeeOut(BaseModel)`: all profile fields + `service_ids: list[str]` + timestamps + `from_domain` classmethod
- `CustomerCreate(BaseModel)`: `name: str`, `email: str`, `phone: str | None = None`, `notes: str | None = None`
- `CustomerUpdate(BaseModel)`: all fields optional (including `notes`)
- `CustomerOut(BaseModel)`: all profile fields + `notes`, `is_active` + timestamps + `from_domain` classmethod
- `ServiceCreate(BaseModel)`: `name: str`, `description: str | None = None`, `duration_minutes: int` (validated > 0)
- `ServiceUpdate(BaseModel)`: all fields optional
- `ServiceOut(BaseModel)`: all fields + timestamps + `from_domain` classmethod

#### Scenario: ServiceCreate rejects zero duration
- **WHEN** `ServiceCreate(name="X", duration_minutes=0)` is constructed
- **THEN** Pydantic raises `ValidationError`

### Requirement: EmployeeAvailabilityOut represents smart booking results
The system SHALL define `EmployeeAvailabilityOut(BaseModel)` with fields: `employee: EmployeeOut` and `slots: list[SlotOut]`.

#### Scenario: Serialises correctly
- **WHEN** an `EmployeeAvailabilityOut` is serialised via `model_dump(mode="json")`
- **THEN** output contains `employee` object and `slots` array with ISO 8601 datetimes

### Requirement: AppointmentCreate gains optional FK fields
`AppointmentCreate` SHALL gain optional fields: `employee_id: str | None = None`, `customer_id: str | None = None`, `service_id: str | None = None`.

### Requirement: AppointmentOut exposes employee, customer, service references
`AppointmentOut` SHALL gain fields: `employee_id: str | None`, `customer_id: str | None`, `service_id: str | None`.
