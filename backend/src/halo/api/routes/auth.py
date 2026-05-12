from __future__ import annotations

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from halo.api.deps import get_auth_service, get_current_user
from halo.api.limiter import limiter
from halo.api.models.auth import (
    ChangePasswordRequest,
    DevSwitchRequest,
    LoginRequest,
    LoginResponse,
    UserBasicOut,
)
from halo.domain.auth.models import User
from halo.domain.auth.service import AuthService, get_token_jti_exp
from halo.exceptions import BadRequestError
from halo.settings import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def login_rate_key(request: Request) -> str:
    client_ip = request.client.host if request.client else "unknown"
    email = ""
    try:
        if hasattr(request, "_body") and request._body:
            body = json.loads(request._body)
            email = body.get("email", "") if isinstance(body, dict) else ""
    except Exception:
        logger.warning("Failed to parse request body for login rate key", exc_info=True)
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
    except BadRequestError as e:
        raise HTTPException(status_code=401, detail=e.message) from None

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
                must_change_password=user.must_change_password,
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
    except BadRequestError as e:
        raise HTTPException(status_code=401, detail=e.message) from None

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
            except (ValueError, Exception):
                logger.exception("Failed to blacklist token during logout")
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
        must_change_password=user.must_change_password,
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
    except BadRequestError as e:
        raise HTTPException(status_code=400, detail=e.message) from None
    return Response(status_code=204)


@router.post("/dev-switch")
async def dev_switch(
    body: DevSwitchRequest,
    auth_svc: AuthService = Depends(get_auth_service),
) -> Response:
    if settings.app_env != "dev":
        raise HTTPException(status_code=404)
    user = await auth_svc.get_user_by_email(body.email)
    if user is None or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")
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
                must_change_password=user.must_change_password,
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
