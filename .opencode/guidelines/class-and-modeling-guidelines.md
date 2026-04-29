# Lesson: Class And Modeling Guidelines

**Last Updated:** 2026-03-17
**Context:** Python services in zy projects

---

## Context

We want consistent patterns for modeling domain behavior and validating inputs in Python. The principle is:

- Use `@dataclass` for domain/business logic classes.
- Use Pydantic models for validation/DTOs at system boundaries and for configuration.

This lesson captures concrete patterns, examples, and when to reach for mixins, metaclasses, and other class design tools.

## Pattern: Pydantic Models For Validation & DTOs

### BaseModel DTOs

```python
from pydantic import BaseModel

class CreateUserRequest(BaseModel):
    email: str
    name: str | None = None

class UserResponse(BaseModel):
    id: int
    email: str
```

### Field Constraints (Field, Constrained Types)

```python
from pydantic import BaseModel, Field, constr

class Product(BaseModel):
    name: constr(min_length=1, max_length=100)
    price: float = Field(ge=0, description="Price in USD")
    tags: list[str] = Field(default_factory=list)
```

### Validators (field_validator, model_validator)

```python
from pydantic import BaseModel, field_validator, model_validator

class Signup(BaseModel):
    email: str
    password: str
    confirm_password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self
```

### Settings / Config Models (pydantic-settings)

```python
from pydantic_settings import BaseSettings

class AppSettings(BaseSettings):
    db_url: str
    debug: bool = False

    class Config:
        env_file = ".env"

settings = AppSettings()
```

### Model Configuration (model_config / Config)

```python
from pydantic import BaseModel, ConfigDict

class UserDTO(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )

    id: int
    email: str
```

### Serialization / Parsing

```python
user = UserDTO(id=1, email="x@example.com")

data = user.model_dump()
json_str = user.model_dump_json()

parsed = UserDTO.model_validate({"id": 1, "email": "x@example.com"})
```

### Custom Types (Simple Example)

```python
from pydantic import BaseModel, field_validator

class NonEmptyStr(str):
    pass

class Item(BaseModel):
    name: NonEmptyStr

    @field_validator("name")
    @classmethod
    def name_must_be_non_empty(cls, v: str) -> NonEmptyStr:
        if not v.strip():
            raise ValueError("name cannot be empty")
        return NonEmptyStr(v)
```

### ORM / from_attributes

```python
from pydantic import BaseModel, ConfigDict

class UserORM:
    def __init__(self, id: int, email: str):
        self.id = id
        self.email = email

class UserDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str

row = UserORM(1, "x@example.com")
dto = UserDTO.model_validate(row)
```

## Pattern: Dataclasses For Domain Logic

### Dataclass Child Of Non-Dataclass Base

You can inherit from a non-dataclass base, but you must wire `__init__` yourself (usually in `__post_init__`).

```python
class BaseConnection:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

from dataclasses import dataclass

@dataclass
class AuthenticatedConnection(BaseConnection):
    token: str

    def __post_init__(self) -> None:
        super().__init__(host="localhost", port=5432)

    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}
```

Prefer composition or making the base a dataclass too when you control it, since mixing construction semantics can be surprising.

### Domain Dataclass Separate From Pydantic DTO

```python
from dataclasses import dataclass
from pydantic import BaseModel

class CreateOrderRequest(BaseModel):
    items: list[float]

@dataclass
class Order:
    items: list[float]

    def subtotal(self) -> float:
        return sum(self.items)

def create_order_from_request(req: CreateOrderRequest) -> Order:
    return Order(items=req.items)
```

### Immutability And Invariants

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Money:
    amount: int  # cents
    currency: str

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("amount must be non-negative")

    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("currency mismatch")
        return Money(self.amount + other.amount, self.currency)
```

## Pattern: Composition Over Inheritance

Prefer composition for injecting behavior instead of deep inheritance.

```python
from dataclasses import dataclass

class PricingService:
    def total_with_tax(self, subtotal: float) -> float:
        return subtotal * 1.2

@dataclass
class Order:
    item_prices: list[float]
    pricing: PricingService

    def total(self) -> float:
        subtotal = sum(self.item_prices)
        return self.pricing.total_with_tax(subtotal)
```

## Pattern: Mixins, ABCs, Metaclasses, Protocols

### Mixins

Use mixins for small, reusable behavior slices.

```python
import logging

class LoggingMixin:
    @property
    def logger(self) -> logging.Logger:
        return logging.getLogger(self.__class__.__name__)

class PaymentService(LoggingMixin):
    def charge(self, amount: int) -> None:
        self.logger.info("Charging %s cents", amount)
```

### Abstract Base Classes (ABCs)

```python
from abc import ABC, abstractmethod

class UserRepository(ABC):
    @abstractmethod
    def get(self, user_id: int) -> "User":
        ...

    @abstractmethod
    def save(self, user: "User") -> None:
        ...

class SqlUserRepository(UserRepository):
    def __init__(self, conn):
        self.conn = conn

    def get(self, user_id: int) -> "User":
        ...

    def save(self, user: "User") -> None:
        ...
```

### Metaclasses (Use Sparingly)

```python
class HandlerMeta(type):
    registry: dict[str, type] = {}

    def __new__(mcls, name, bases, namespace, **kwargs):
        cls = super().__new__(mcls, name, bases, namespace)
        if not name.startswith("Base"):
            HandlerMeta.registry[name] = cls
        return cls

class BaseHandler(metaclass=HandlerMeta):
    pass

class CreateUserHandler(BaseHandler):
    pass

assert "CreateUserHandler" in HandlerMeta.registry
```

### Protocols (Structural Typing)

```python
from typing import Protocol

class MessageSender(Protocol):
    def send(self, recipient: str, body: str) -> None:
        ...

class EmailSender:
    def send(self, recipient: str, body: str) -> None:
        print(f"Email to {recipient}: {body}")

def notify(sender: MessageSender, user_email: str) -> None:
    sender.send(user_email, "Welcome!")
```

## Additional Class Design Considerations

### Dependency Injection

```python
from dataclasses import dataclass

class EmailGateway:
    def send(self, to: str, body: str) -> None:
        ...

@dataclass
class WelcomeService:
    email_gateway: EmailGateway

    def welcome(self, email: str) -> None:
        self.email_gateway.send(email, "Welcome!")
```

### Equality And Hashing

```python
from dataclasses import dataclass

@dataclass(eq=True, frozen=True)
class UserId:
    value: int

@dataclass(eq=False)
class User:
    id: UserId
    email: str

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, User):
            return NotImplemented
        return self.id == other.id
```

### Properties

```python
from dataclasses import dataclass

@dataclass
class Rectangle:
    width: float
    height: float

    @property
    def area(self) -> float:
        return self.width * self.height
```

### Concurrency And Thread Safety

Favor immutable objects when sharing across threads or tasks.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class ConfigSnapshot:
    feature_enabled: bool
    max_connections: int

current_config = ConfigSnapshot(feature_enabled=True, max_connections=100)
```

## Checklist

- [ ] Use Pydantic models for validation, DTOs, and config.
- [ ] Use dataclasses for domain/business logic.
- [ ] Prefer composition over inheritance for behavior sharing.
- [ ] Use mixins and metaclasses sparingly and intentionally.
- [ ] Make invariants explicit (validators or __post_init__).
