# Lesson: FastAPI routes -> service -> DAO pattern

**Last Updated:** 2026-03-16
**Context:** Python FastAPI backends in zy projects.

---

## Context

We build FastAPI backends where HTTP concerns (routing, validation, error translation) should be clearly separated from business logic and persistence. A consistent layering pattern makes it easier to test, evolve, and reuse logic.

The example below uses a `Trip` domain with three layers:
- `routes`: FastAPI endpoint definitions
- `service`: business logic, validation, orchestration
- `dao`: data access and persistence via SQLAlchemy sessions

The project structure under `src/app` reflects this separation:

```text
src/app
├── routes          # API endpoints (FastAPI routers)
│   ├── docs        # Endpoint docs
│   ├── places.py   # Domain endpoints
│   ├── sources.py
│   └── trips.py
├── domain          # Services, DAO, models
│   ├── places
│   │   ├── dao.py
│   │   └── models.py
│   ├── sources
│   │   ├── dao.py
│   │   ├── models.py
│   │   └── service.py
│   └── trips
│       ├── dao.py
│       ├── models.py
│       └── service.py
├── infrastructure  # database, utils, other setup
└── core            # constants, exceptions, settings
```

## Pattern

Follow a three-layer convention:

- `routes`: thin FastAPI endpoints that:
  - Define HTTP interface (path, method, status code, response model)
  - Handle dependency injection (e.g., DB sessions)
  - Translate domain errors into HTTP errors (`HTTPException`)
  - Delegate all business logic to services

- `service`: domain-specific classes (e.g., `TripService`) that:
  - Encapsulate business rules and validation
  - Orchestrate DAO calls
  - Raise domain exceptions (e.g., `TripValidationError`) instead of HTTP errors
  - Map between domain models / DTOs (e.g., Pydantic schemas and ORM models)

- `dao`: data access objects (e.g., `TripDAO`) that:
  - Wrap the SQLAlchemy `Session`
  - Expose persistence operations (`create`, `exists_by_name`, `get`, etc.)
  - Do not contain business logic

## Steps/Implementation

1. **Define the route** under `src/app/routes/<domain>.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.domain.trips.models import TripCreate, TripOut, TripError
from app.domain.trips.service import TripService, TripValidationError
from app.infrastructure.schema import get_db_session


router = APIRouter(prefix="/trips", tags=["trips"])
service = TripService()


@router.post(
    "/",
    response_model=TripOut,
    status_code=201,
    responses={400: {"model": TripError, "description": "Trip creation error"}},
)
async def create_trip(
    payload: TripCreate,
    session: Session = Depends(get_db_session),
) -> TripOut:
    """Create a trip."""

    try:
        return await service.create_trip(payload, session)
    except TripValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
```

2. **Implement the service** under `src/app/domain/trips/service.py`:

```python
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.domain.trips.dao import TripDAO
from app.domain.trips.models import TripCreate, TripOut


class TripValidationError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


@dataclass
class TripService:
    """Service layer for trips."""

    async def create_trip(self, payload: TripCreate, session: Session) -> TripOut:
        dao = TripDAO(session=session)
        name = (payload.name or "").strip()
        if not name:
            raise TripValidationError(
                "TRIP_EMPTY_NAME",
                "Trip name cannot be empty.",
            )

        # TODO: when user scoping is added, restrict this check per user.
        if dao.exists_by_name(name):
            raise TripValidationError(
                "TRIP_DUPLICATE_NAME",
                "Trip name already exists.",
            )

        # Use the trimmed name for persistence
        payload = TripCreate(name=name, description=payload.description)
        trip = dao.create(payload)

        return TripOut(
            id=trip.id,
            name=trip.name,
            description=trip.description,
            created_at=trip.created_at,
        )
```

3. **Implement the DAO** under `src/app/domain/trips/dao.py`:

```python
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.infrastructure.schema import Trip
from app.domain.trips.models import TripCreate


@dataclass
class TripDAO:
    """Data access object for Trip.

    Wraps a SQLAlchemy Session and provides methods to persist and retrieve
    Trip entities along with their associated sources.
    """

    session: Session

    def exists_by_name(self, name: str) -> bool:
        return (
            self.session.query(Trip)
            .filter(Trip.name == name)
            .limit(1)
            .first()
            is not None
        )

    def create(self, data: TripCreate) -> Trip:
        trip = Trip(name=data.name, description=data.description)

        self.session.add(trip)
        self.session.commit()
        self.session.refresh(trip)
        return trip
```

4. **Wire routers** in `src/app/main.py` (or equivalent) by including each domain router:

```python
from fastapi import FastAPI

from app.routes import trips, places, sources, trip_segments


def create_app() -> FastAPI:
    app = FastAPI()
    app.include_router(trips.router)
    app.include_router(trip_segments.router)
    app.include_router(places.router)
    app.include_router(sources.router)
    return app
```

5. **Model subdomains** (for example, `trip segments`) using the same layering while keeping URLs and packages aligned.

### Subdomains (example: trip segments)

For subdomains like `trip segments` that conceptually belong to a parent domain (`trips`) and live under a nested URL such as `/trips/{trip_id}/segments`, apply this pattern:

- Keep `routes` flat: one router module per subdomain under `src/app/routes`.
- Mirror the hierarchy in `domain` using a subpackage under the parent domain.

Example filesystem layout:

```text
src/app
├── routes
│   ├── trips.py          # trip routes
│   └── trip_segments.py  # trip segments routes (subdomain)
└── domain
    └── trips
        ├── dao.py
        ├── models.py
        ├── service.py
        └── segments
            ├── __init__.py
            ├── dao.py
            ├── models.py
            └── service.py
```

Route layer for the subdomain (`src/app/routes/trip_segments.py`):

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.domain.trips.segments.models import (
    TripSegmentCreate,
    TripSegmentOut,
    TripSegmentError,
)
from app.domain.trips.segments.service import TripSegmentService
from app.infrastructure.schema import get_db_session


router = APIRouter(
    prefix="/trips/{trip_id}/segments",
    tags=["trip-segments"],
)

service = TripSegmentService()


@router.get("/", response_model=list[TripSegmentOut])
async def list_segments(
    trip_id: int,
    session: Session = Depends(get_db_session),
) -> list[TripSegmentOut]:
    return await service.list_segments(trip_id=trip_id, session=session)


@router.post(
    "/",
    response_model=TripSegmentOut,
    status_code=201,
    responses={400: {"model": TripSegmentError, "description": "Segment error"}},
)
async def add_segment(
    trip_id: int,
    payload: TripSegmentCreate,
    session: Session = Depends(get_db_session),
) -> TripSegmentOut:
    try:
        return await service.add_segment(
            trip_id=trip_id,
            payload=payload,
            session=session,
        )
    except TripSegmentError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
```

Service layer for the subdomain (`src/app/domain/trips/segments/service.py`):

```python
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.domain.trips.dao import TripDAO
from app.domain.trips.segments.dao import TripSegmentDAO
from app.domain.trips.segments.models import TripSegmentCreate, TripSegmentOut


class TripSegmentError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


@dataclass
class TripSegmentService:
    """Service layer for trip segments."""

    async def list_segments(
        self,
        trip_id: int,
        session: Session,
    ) -> list[TripSegmentOut]:
        segment_dao = TripSegmentDAO(session=session)
        segments = segment_dao.list_for_trip(trip_id=trip_id)
        return [TripSegmentOut.from_orm(seg) for seg in segments]

    async def add_segment(
        self,
        trip_id: int,
        payload: TripSegmentCreate,
        session: Session,
    ) -> TripSegmentOut:
        trip_dao = TripDAO(session=session)
        if not trip_dao.exists(trip_id):
            raise TripSegmentError("TRIP_NOT_FOUND", "Trip does not exist.")

        name = (payload.name or "").strip()
        if not name:
            raise TripSegmentError(
                "SEGMENT_EMPTY_NAME",
                "Segment name cannot be empty.",
            )

        segment_dao = TripSegmentDAO(session=session)
        segment = segment_dao.create(trip_id=trip_id, data=payload)

        return TripSegmentOut.from_orm(segment)
```

DAO layer for the subdomain (`src/app/domain/trips/segments/dao.py`):

```python
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.infrastructure.schema import TripSegment
from app.domain.trips.segments.models import TripSegmentCreate


@dataclass
class TripSegmentDAO:
    """Data access object for TripSegment."""

    session: Session

    def list_for_trip(self, trip_id: int) -> list[TripSegment]:
        return (
            self.session.query(TripSegment)
            .filter(TripSegment.trip_id == trip_id)
            .order_by(TripSegment.id)
            .all()
        )

    def create(self, trip_id: int, data: TripSegmentCreate) -> TripSegment:
        segment = TripSegment(
            trip_id=trip_id,
            name=data.name,
        )
        self.session.add(segment)
        self.session.commit()
        self.session.refresh(segment)
        return segment
```

## Common Mistakes

- Putting business logic directly in route functions instead of in services.
- Letting DAOs raise HTTP-specific errors instead of domain-specific exceptions.
- Skipping the service layer and letting routes talk to DAOs directly.
- Mixing unrelated domains in the same module (e.g., `trips` and `places` logic together).
- Creating circular dependencies between `routes`, `domain`, and `infrastructure`.
- Not keeping `dao` methods small and focused on persistence concerns only.

## Checklist

- [ ] For each domain, create `routes/<domain>.py` with FastAPI endpoints.
- [ ] Create `domain/<domain>/service.py` for business logic.
- [ ] Create `domain/<domain>/dao.py` for database persistence.
- [ ] Keep routes thin; delegate logic to services.
- [ ] Keep DAOs free of business rules and HTTP concerns.
- [ ] Use domain-specific exceptions in services and translate them to HTTP exceptions in routes.

## Why This Matters

This pattern keeps FastAPI applications modular and maintainable. By separating HTTP, business logic, and persistence, we can:
- Test services and DAOs without HTTP machinery
- Change persistence (e.g., different database or ORM) without touching routes
- Evolve domain rules without rewriting endpoints
- Onboard new developers quickly with a consistent structure across zy FastAPI projects.
