from __future__ import annotations

from datetime import datetime, UTC
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from halo.infrastructure.orm import User as UserORM


class UserRole(StrEnum):
    ADMIN = "admin"
    OUTLET_ADMIN = "outlet_admin"
    STAFF = "staff"


class User(BaseModel):
    id: str
    email: str
    password_hash: str
    role: UserRole = UserRole.STAFF
    employee_id: str | None = None
    is_active: bool = True
    must_change_password: bool = False
    employee_name: str | None = None
    outlet_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    model_config = {"from_attributes": True}

    @classmethod
    def new(
        cls,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.STAFF,
        employee_id: str | None = None,
    ) -> User:
        return cls(
            id=str(uuid4()),
            email=email,
            password_hash=password_hash,
            role=role,
            employee_id=employee_id,
        )

    def to_orm(self) -> UserORM:
        from halo.infrastructure.orm import User as UserORM

        return UserORM(
            id=self.id,
            email=self.email,
            password_hash=self.password_hash,
            role=self.role,
            employee_id=self.employee_id,
            is_active=self.is_active,
            must_change_password=self.must_change_password,
        )
