from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from halo.domain.auth.models import User, UserRole


class LoginRequest(BaseModel):
    email: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    must_change_password: bool = False
    user: UserBasicOut | None = None


class UserBasicOut(BaseModel):
    id: str
    email: str
    role: str
    employee_id: str | None = None
    employee_name: str | None = None
    must_change_password: bool = False
    outlet_ids: list[str] = []


class UserOut(BaseModel):
    id: str
    email: str
    role: str
    employee_id: str | None
    employee_name: str | None = None
    outlet_ids: list[str] = []
    is_active: bool = True
    must_change_password: bool = False
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, user: User) -> UserOut:
        return cls(
            id=user.id,
            email=user.email,
            role=user.role,
            employee_id=user.employee_id,
            employee_name=user.employee_name,
            outlet_ids=user.outlet_ids,
            is_active=user.is_active,
            must_change_password=user.must_change_password,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )


class UserCreateRequest(BaseModel):
    email: str
    password: str
    role: UserRole
    employee_id: str | None = None


class UserUpdateRequest(BaseModel):
    email: str | None = None
    role: UserRole | None = None
    employee_id: str | None = None


class ResetPasswordRequest(BaseModel):
    new_password: str


class DevSwitchRequest(BaseModel):
    email: str
