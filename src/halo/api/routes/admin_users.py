from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response

from halo.api.deps import get_auth_service, require_admin
from halo.api.models.auth import (
    ResetPasswordRequest,
    UserCreateRequest,
    UserOut,
    UserUpdateRequest,
)
from halo.domain.auth.models import User
from halo.domain.auth.service import AuthService

router = APIRouter(
    prefix="/admin/users",
    tags=["admin-users"],
    dependencies=[Depends(require_admin)],
)


@router.get("")
async def list_users(
    auth_svc: AuthService = Depends(get_auth_service),
) -> list[UserOut]:
    users = await auth_svc._dao.list_all()
    return [UserOut.from_domain(u) for u in users]


@router.post("", status_code=201)
async def create_user(
    body: UserCreateRequest,
    auth_svc: AuthService = Depends(get_auth_service),
) -> UserOut:
    existing = await auth_svc._dao.get_by_email(body.email)
    if existing is not None:
        raise HTTPException(status_code=409, detail="Email already exists")
    user = await auth_svc._dao.create_user(
        email=body.email,
        password=body.password,
        role=body.role,
        employee_id=body.employee_id,
    )
    refreshed = await auth_svc._dao.get_by_id(user.id)
    return UserOut.from_domain(refreshed or user)


@router.patch("/{user_id}")
async def update_user(
    user_id: str,
    body: UserUpdateRequest,
    auth_svc: AuthService = Depends(get_auth_service),
) -> UserOut:
    user = await auth_svc._dao.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if body.email is not None:
        user.email = body.email
    if body.role is not None:
        user.role = body.role
    if body.employee_id is not None:
        user.employee_id = body.employee_id
    await auth_svc._dao.update(user)
    refreshed = await auth_svc._dao.get_by_id(user.id)
    return UserOut.from_domain(refreshed or user)


@router.delete("/{user_id}", status_code=204)
async def deactivate_user(
    user_id: str,
    admin: User = Depends(require_admin),
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    if admin.id == user_id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")
    user = await auth_svc._dao.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await auth_svc._dao.deactivate(user_id)
    return Response(status_code=204)


@router.post("/{user_id}/reactivate", status_code=204)
async def reactivate_user(
    user_id: str,
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    user = await auth_svc._dao.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await auth_svc._dao.reactivate(user_id)
    return Response(status_code=204)


@router.post("/{user_id}/reset-password", status_code=204)
async def reset_password(
    user_id: str,
    body: ResetPasswordRequest,
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    try:
        await auth_svc.reset_password(user_id, body.new_password)
    except ValueError:
        raise HTTPException(status_code=404, detail="User not found") from None
    return Response(status_code=204)
