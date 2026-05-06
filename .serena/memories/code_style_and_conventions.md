# Code Style & Conventions

## Imports
- Every `.py` starts with `from __future__ import annotations`
- Absolute imports only (no relative `from .`)
- Groups: stdlib → third-party → internal

## Naming
| Category | Convention | Example |
|---|---|---|
| Classes | PascalCase | `AppointmentRepository` |
| Functions/methods | snake_case | `create_appointment` |
| Private helpers | `_snake_case` | `_to_row`, `_from_row` |
| Constants | UPPER_SNAKE | `SYSTEM_INSTRUCTIONS` |
| Enums | UPPER_SNAKE values | `CONFIRMED`, `CANCELLED` |
| Tests | `test_<what>_<condition>_<outcome>` | `test_create_overlapping_raises_conflict` |

## Types
- Annotate all params and returns including `-> None`
- `str | None` over `Optional[str]`
- `list[T]`, `dict[K, V]` (lowercase generics)
- `@dataclass` for service/manager classes; `BaseModel` for DTOs/validation/API models
- SQLAlchemy: `Mapped[str]`, `mapped_column()`

## Ruff config
- `line-length = 100`
- Rules: E, W, F, I, B, C4, UP — `I001` ignored
- `B008` ignored in `api/**/*.py`, `E501` ignored in `cli/seed.py`
- No `SIM` rules

## Error Handling
1. Union return for expected domain failures: `-> Appointment | ConflictError`
2. `raise ValueError` for precondition violations
3. Catch at agent tool boundary, return `str` to LLM
4. `assert` for programmer errors only

## ORM
- All entity tables: `BaseEntityMixin` (`created_at` + `updated_at`)
- Junction tables & `Message`: no mixin
- All PKs: `sa.String` (UUID strings)
- `expire_on_commit=False`

## Config
- `pydantic-settings.BaseSettings` with `env_nested_delimiter = "__"`
- Never read `os.environ` directly — always import `settings`

## Domain Pattern
- DAOs: `@dataclass` accepting `session: AsyncSession`
- Services: `@dataclass` accepting `session: AsyncSession`
- Domain models: Pydantic `BaseModel` with `@classmethod def new(cls, ...) -> Self`
- ORM→domain: module-level `_from_row()` in `dao.py`
