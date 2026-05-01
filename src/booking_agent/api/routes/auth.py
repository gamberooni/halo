from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from booking_agent.api.deps import get_auth_service, get_current_user
from booking_agent.api.limiter import limiter
from booking_agent.api.models.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    UserBasicOut,
)
from booking_agent.domain.auth.models import User
from booking_agent.domain.auth.service import AuthService, get_token_jti_exp
from booking_agent.settings import settings

router = APIRouter(prefix="/auth", tags=["auth"])


def login_rate_key(request: Request) -> str:
    client_ip = request.client.host if request.client else "unknown"
    email = ""
    try:
        if hasattr(request, "_body") and request._body:
            import json

            body = json.loads(request._body)
            email = body.get("email", "")
    except Exception:
        pass
    if email:
        return f"{client_ip}:{email}"
    return client_ip


@router.post("/login")
@limiter.limit(settings.auth.login_rate_limit, key_func=login_rate_key)
async def login(
    request: Request,
    body: LoginRequest,
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    try:
        user = await auth_svc.authenticate(body.email, body.password)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid email or password") from None

    access_token = auth_svc.create_access_token(user)
    refresh_token = auth_svc.create_refresh_token(user)

    response = Response(
        content=LoginResponse(
            access_token=access_token,
            must_change_password=user.must_change_password,
            user=UserBasicOut(
                id=user.id,
                email=user.email,
                role=user.role,
                employee_id=user.employee_id,
                employee_name=user.employee_name,
                outlet_ids=user.outlet_ids,
            ),
        ).model_dump_json(),
        media_type="application/json",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=settings.auth.refresh_token_expire_days * 24 * 60 * 60,
        samesite="lax",
        secure=settings.auth.cookie_secure,
    )
    return response


@router.post("/refresh")
@limiter.limit(settings.auth.refresh_rate_limit)
async def refresh_token(
    request: Request,
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    refresh_tok = request.cookies.get("refresh_token")
    if refresh_tok is None:
        raise HTTPException(status_code=401, detail="No refresh token")

    try:
        user = await auth_svc.verify_refresh_token(refresh_tok)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token") from None

    access_token = auth_svc.create_access_token(user)
    return Response(
        content=LoginResponse(
            access_token=access_token,
            must_change_password=user.must_change_password,
        ).model_dump_json(),
        media_type="application/json",
    )


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    refresh_tok = request.cookies.get("refresh_token")
    if refresh_tok is not None:
        result = get_token_jti_exp(refresh_tok)
        if result is not None:
            jti, expires_at = result
            try:
                await auth_svc.blacklist_token(jti, expires_at)
            except Exception:
                pass
    response = Response(status_code=204)
    response.delete_cookie(key="refresh_token")
    return response


@router.get("/me")
async def get_me(
    user: User = Depends(get_current_user),
) -> UserBasicOut:
    return UserBasicOut(
        id=user.id,
        email=user.email,
        role=user.role,
        employee_id=user.employee_id,
        employee_name=user.employee_name,
        outlet_ids=user.outlet_ids,
    )


@router.post("/change-password", status_code=204)
async def change_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    try:
        await auth_svc.change_password(user, body.current_password, body.new_password)
    except ValueError:
        raise HTTPException(status_code=400, detail="Current password is incorrect") from None
    return Response(status_code=204)
