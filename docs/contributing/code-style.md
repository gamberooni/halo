# Code Style & Conventions

Naming conventions, import rules, formatting standards, and project-specific patterns for both the Python backend and TypeScript frontend.

← [Back to CONTRIBUTING.md](../../CONTRIBUTING.md)

---

## Python backend

### Formatting and linting

All Python code is formatted and linted by [ruff](https://docs.astral.sh/ruff/). The configuration is in `backend/pyproject.toml`:

- **Line length:** 100 characters
- **Rules enabled:** E, W, F (pyflakes/pycodestyle), I (isort), B (bugbear), C4 (comprehensions), UP (pyupgrade)
- **Per-file ignores:** `api/**/*.py` ignores B008 (FastAPI uses `Depends()` in default args, which ruff flags as a B008 violation), `seed.py` ignores E501 (long lines are acceptable in the seed script)

Run formatting and linting before committing:

```bash
make lint     # check only
make format   # reformat in place
```

Pre-commit hooks run both automatically on staged files.

### Every file starts with `from __future__ import annotations`

Every `.py` file in the project begins with this import. It enables PEP 563 postponed evaluation of annotations, which allows forward references in type hints without quoting them. There are no exceptions to this rule.

```python
from __future__ import annotations

import asyncio
from dataclasses import dataclass
...
```

### Import ordering

Imports are grouped in order: stdlib → third-party → internal. Always use **absolute imports** — never relative imports. The ruff `I` ruleset enforces import sorting automatically.

```python
# Correct
from __future__ import annotations

import asyncio
from dataclasses import dataclass

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.appointments.models import Appointment
from halo.settings import settings

# Wrong — relative imports are not used
from .models import Appointment
from ..settings import settings
```

### Naming conventions

| Category | Convention | Example |
|----------|------------|---------|
| Classes | `PascalCase` | `AppointmentService`, `UserRole` |
| Functions and methods | `snake_case` | `create_appointment`, `get_by_id` |
| Module-level private helpers | `_snake_case` | `_from_row`, `_to_row`, `_friendly_error` |
| Private instance attributes | `self._name` | `self._dao`, `self._engine` |
| Constants and module-level data | `UPPER_SNAKE_CASE` | `SYSTEM_INSTRUCTIONS`, `ALL_TABLES` |
| Enum values | `UPPER_SNAKE_CASE` | `CONFIRMED`, `OUTLET_ADMIN` |
| Test functions | `test_<what>_<condition>_<outcome>` | `test_create_overlapping_raises_conflict` |
| Test classes | `Test<Subject>` | `TestConflictDetection`, `TestAppointmentService` |

### Type annotations

Annotate all function parameters and return types, including `-> None`:

```python
async def create(self, appointment: Appointment) -> Appointment: ...
async def close(self) -> None: ...
```

Use the modern union syntax — `str | None` instead of `Optional[str]`. Use lowercase generics — `list[T]`, `dict[K, V]` instead of `List[T]`, `Dict[K, V]`.

```python
# Correct
def get_by_id(self, appointment_id: str) -> Appointment | None: ...
def list_all(self) -> list[Appointment]: ...

# Wrong
from typing import Optional, List
def get_by_id(self, appointment_id: str) -> Optional[Appointment]: ...
def list_all(self) -> List[Appointment]: ...
```

For SQLAlchemy 2.x ORM models, use the typed declarative syntax:

```python
class AppointmentORM(Base, BaseEntityMixin):
    __tablename__ = "appointments"
    id: Mapped[str] = mapped_column(sa.String, primary_key=True)
    title: Mapped[str] = mapped_column(sa.String, nullable=False)
    employee_id: Mapped[str | None] = mapped_column(sa.String, sa.ForeignKey("employees.id"), nullable=True)
```

### Type checking

Static type checking with `ty` is planned but not yet enforced. `make type-check` is currently a no-op, and the CI type-check step is commented out. Write well-typed code; enforcement will be added when `ty` becomes reliably installable.

### Dataclasses vs BaseModel

| Use `@dataclass` for | Use `BaseModel` for |
|----------------------|---------------------|
| Services and DAOs (stateful, accept `session`) | Domain models (data transfer, no behavior) |
| Dependency containers (`BookingDeps`) | API request/response models |
| Config objects passed around at runtime | Settings sub-models |

Services use `field(init=False)` to compose sub-services via `__post_init__`, keeping the public constructor clean:

```python
@dataclass
class AppointmentService:
    session: AsyncSession
    db: Database | None = field(default=None, kw_only=True)

    _dao: AppointmentDAO = field(init=False)
    _employee_svc: EmployeeService = field(init=False)

    def __post_init__(self) -> None:
        self._dao = AppointmentDAO(self.session)
        self._employee_svc = EmployeeService(self.session)
```

### Enums

Use `class XxxStatus(str, Enum)` or `class XxxStatus(StrEnum)` for string enums:

```python
class AppointmentStatus(StrEnum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    PENDING_CONFIRMATION = "pending_confirmation"
```

---

## TypeScript frontend

### Formatting and linting

TypeScript code is linted by ESLint. Run:

```bash
npm run lint  # from frontend/
# or
make frontend-test  # includes lint as part of CI check
```

The Vite build also runs `tsc -b` before bundling, so TypeScript errors will fail the build.

### Component naming

All React components use `PascalCase` filenames that match the default export name exactly:

```
EmployeesPage.tsx        → export default function EmployeesPage() {}
CustomerSearchInput.tsx  → export default function CustomerSearchInput() {}
AdminLayout.tsx          → export default function AdminLayout() {}
```

### Props typing

Props are typed inline for simple components, or via a named interface for complex ones:

```typescript
// Simple — inline
export default function Badge({ label, variant }: { label: string; variant?: "default" | "success" }) {}

// Complex — named interface
interface EmployeesPageProps {
  outletId?: string;
  hideOutletColumn?: boolean;
  hideOutletAssignment?: boolean;
}
export default function EmployeesPage({ outletId, hideOutletColumn = false, ... }: EmployeesPageProps = {}) {}
```

The `= {}` default argument pattern for pages is intentional — it allows the same page component to be rendered from multiple route contexts (e.g., the admin and outlet shells) with different prop combinations.

### Imports

Use `import type` for pure type imports (enforced by `verbatimModuleSyntax` in `tsconfig.app.json`):

```typescript
import type { AppointmentOut } from "../../api/generated/api";
import api from "../../api/axios-instance";
```

Use the `@` alias for imports from `src/`:

```typescript
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";
```

### shadcn/ui components

shadcn/ui components are copied into `src/components/ui/` and owned by the project — do not import from `@shadcn/ui` as a package dependency. When updating a primitive, edit the file in `src/components/ui/` directly.

Use the `cn()` utility from `src/lib/utils.ts` for all conditional class merging:

```typescript
import { cn } from "@/lib/utils";

<div className={cn("base-class", condition && "conditional-class", className)} />
```

### Data fetching style

The dominant pattern throughout the codebase is `useEffect` + direct axios calls + manual loading state. TanStack Query is installed but not yet used in feature pages. When adding new data fetching, follow the existing pattern for consistency:

```typescript
const [items, setItems] = useState<ItemOut[]>([]);
const [isLoading, setIsLoading] = useState(true);

useEffect(() => {
  let cancelled = false;
  (async () => {
    setIsLoading(true);
    try {
      const res = await api.get("/items");
      if (!cancelled) setItems(res.data);
    } catch {
      if (!cancelled) toast.error("Failed to load items");
    } finally {
      if (!cancelled) setIsLoading(false);
    }
  })();
  return () => { cancelled = true; };
}, [dependency]);
```

Use `toast.error()` (sonner) for data fetch errors and `extractApiError(err, fallback)` from `src/lib/utils.ts` for form submit errors.

### Generated API types

The file `src/api/generated/api.ts` is auto-generated by orval. **Do not edit it manually.** Import types from it freely, but do not import or call the generated function wrappers — use the raw `api` axios instance for all HTTP calls.

```typescript
// Correct — import the type, use raw axios
import type { AppointmentOut } from "@/api/generated/api";
const res = await api.get<AppointmentOut[]>("/appointments");

// Wrong — do not use the generated functions
import { listAppointmentsApiAppointmentsGet } from "@/api/generated/api";
```
