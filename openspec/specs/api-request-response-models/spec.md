## ADDED Requirements

### Requirement: Appointment request model validates inputs
The system SHALL define an `AppointmentCreate` Pydantic `BaseModel` with fields: `title: str`, `start_time: datetime`, `end_time: datetime`, `description: str | None = None`. The model SHALL validate that `end_time` is strictly after `start_time`.

#### Scenario: Valid appointment request
- **WHEN** an `AppointmentCreate` is constructed with title "Dentist", start_time before end_time
- **THEN** the model is valid and all fields are accessible

#### Scenario: end_time not after start_time
- **WHEN** an `AppointmentCreate` is constructed with end_time equal to or before start_time
- **THEN** Pydantic raises a `ValidationError`

### Requirement: Appointment response model serialises domain objects
The system SHALL define an `AppointmentOut` Pydantic `BaseModel` with fields: `id: str`, `title: str`, `description: str | None`, `start_time: datetime`, `end_time: datetime`, `status: str`, `created_at: datetime`, and `dry_run: bool = False`. The model SHALL be constructable from an `Appointment` domain dataclass.

#### Scenario: Appointment serialised to JSON
- **WHEN** an `AppointmentOut` is serialised via `.model_dump(mode="json")`
- **THEN** `start_time` and `end_time` are ISO 8601 strings with timezone offset

#### Scenario: Dry-run response includes flag
- **WHEN** an `AppointmentOut` is created with `dry_run=True`
- **THEN** the serialised JSON contains `"dry_run": true`

### Requirement: Appointment list response wraps a collection
The system SHALL define an `AppointmentListOut` Pydantic `BaseModel` with field `appointments: list[AppointmentOut]` and a convenience `from_domain` class method.

#### Scenario: Empty list serialises correctly
- **WHEN** `AppointmentListOut(appointments=[])` is serialised
- **THEN** the result is `{"appointments": []}`

### Requirement: Availability rule request model validates inputs
The system SHALL define an `AvailabilityRuleCreate` Pydantic `BaseModel` with fields: `day_of_week: int` (0–6, validated), `start_time: str` (HH:MM format, validated), `end_time: str` (HH:MM format, validated). The model SHALL validate that `end_time` is after `start_time`.

#### Scenario: Valid rule request
- **WHEN** an `AvailabilityRuleCreate` is constructed with day_of_week=0, start_time="09:00", end_time="17:00"
- **THEN** the model is valid

#### Scenario: Invalid day_of_week
- **WHEN** an `AvailabilityRuleCreate` is constructed with day_of_week=7
- **THEN** Pydantic raises a `ValidationError`

#### Scenario: Invalid time format
- **WHEN** an `AvailabilityRuleCreate` is constructed with start_time="9am"
- **THEN** Pydantic raises a `ValidationError`

### Requirement: Availability rule response model serialises domain objects
The system SHALL define an `AvailabilityRuleOut` Pydantic `BaseModel` with fields: `id: str`, `day_of_week: int`, `start_time: str`, `end_time: str`. The model SHALL be constructable from an `AvailabilityRule` domain dataclass.

#### Scenario: Rule serialised to JSON
- **WHEN** an `AvailabilityRuleOut` is serialised via `.model_dump(mode="json")`
- **THEN** all fields are present and day_of_week is an integer

### Requirement: Availability slot response model represents a free time window
The system SHALL define a `SlotOut` Pydantic `BaseModel` with fields: `start: datetime`, `end: datetime`. The model SHALL be constructable from a `TimeSlot` domain object.

#### Scenario: Slot serialised to JSON
- **WHEN** a `SlotOut` is serialised
- **THEN** `start` and `end` are ISO 8601 strings with timezone offset

### Requirement: Error response model provides structured error details
The system SHALL define an `ErrorDetail` Pydantic `BaseModel` with fields: `code: str` and `message: str`. Route handlers SHALL use this as the body of `HTTPException` `detail` for all domain errors.

#### Scenario: Conflict error response
- **WHEN** a conflict error is returned
- **THEN** the response body contains `{"detail": {"code": "CONFLICT", "message": "..."}}`

---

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
