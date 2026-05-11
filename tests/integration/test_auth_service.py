from __future__ import annotations

import pytest
import jwt as pyjwt

from halo.domain.auth.models import UserRole, User
from halo.domain.auth.service import (
    AuthService,
    hash_password,
    verify_password,
)
from halo.exceptions import BadRequestError
from halo.settings import settings
from datetime import UTC


async def test_hash_and_verify_password():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed)
    assert not verify_password("wrong", hashed)


async def test_authenticate_success(auth_svc: AuthService):
    hashed = hash_password("secret123")
    user = User.new(email="admin@example.com", password_hash=hashed, role=UserRole.ADMIN)
    await auth_svc._dao.create(user)

    result = await auth_svc.authenticate("admin@example.com", "secret123")
    assert result.id == user.id


async def test_authenticate_wrong_password(auth_svc: AuthService):
    hashed = hash_password("secret123")
    user = User.new(email="admin@example.com", password_hash=hashed, role=UserRole.ADMIN)
    await auth_svc._dao.create(user)

    with pytest.raises(BadRequestError, match="Invalid"):
        await auth_svc.authenticate("admin@example.com", "wrong")


async def test_authenticate_unknown_email(auth_svc: AuthService):
    with pytest.raises(BadRequestError, match="Invalid"):
        await auth_svc.authenticate("nobody@example.com", "secret123")


async def test_create_and_verify_access_token(auth_svc: AuthService):
    user = User.new(email="admin@example.com", password_hash="hash", role=UserRole.ADMIN)
    await auth_svc._dao.create(user)

    token = auth_svc.create_access_token(user)
    assert isinstance(token, str)

    verified = await auth_svc.verify_access_token(token)
    assert verified.id == user.id


async def test_expired_access_token_rejected(auth_svc: AuthService):
    import jwt as pyjwt_mod
    from datetime import datetime, timedelta, UTC
    from halo.settings import settings

    user = User.new(email="admin@example.com", password_hash="hash", role=UserRole.ADMIN)
    await auth_svc._dao.create(user)

    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "exp": datetime.now(UTC) - timedelta(minutes=1),
        "type": "access",
    }
    expired_token = pyjwt_mod.encode(
        payload, settings.auth.secret_key, algorithm=settings.auth.algorithm
    )

    with pytest.raises(BadRequestError, match="(?i)expired"):
        await auth_svc.verify_access_token(expired_token)


async def test_create_and_verify_refresh_token(auth_svc: AuthService):
    user = User.new(email="admin@example.com", password_hash="hash", role=UserRole.STAFF)
    await auth_svc._dao.create(user)

    token = auth_svc.create_refresh_token(user)
    verified = await auth_svc.verify_refresh_token(token)
    assert verified.id == user.id


# 8.1 — jti claim present in both token types
async def test_access_token_has_jti(auth_svc: AuthService):
    user = User.new(email="u@example.com", password_hash="hash", role=UserRole.STAFF)
    await auth_svc._dao.create(user)

    token = auth_svc.create_access_token(user)
    payload = pyjwt.decode(token, settings.auth.secret_key, algorithms=[settings.auth.algorithm])
    assert "jti" in payload
    assert payload["jti"]


async def test_refresh_token_has_jti(auth_svc: AuthService):
    user = User.new(email="u@example.com", password_hash="hash", role=UserRole.STAFF)
    await auth_svc._dao.create(user)

    token = auth_svc.create_refresh_token(user)
    payload = pyjwt.decode(token, settings.auth.secret_key, algorithms=[settings.auth.algorithm])
    assert "jti" in payload
    assert payload["jti"]


# 8.2 — verify_refresh_token rejects a blacklisted token
async def test_verify_refresh_token_rejects_blacklisted(auth_svc: AuthService):
    from datetime import datetime

    user = User.new(email="u@example.com", password_hash="hash", role=UserRole.STAFF)
    await auth_svc._dao.create(user)

    token = auth_svc.create_refresh_token(user)
    payload = pyjwt.decode(token, settings.auth.secret_key, algorithms=[settings.auth.algorithm])
    jti = payload["jti"]
    expires_at = datetime.fromtimestamp(payload["exp"], tz=UTC)

    await auth_svc.blacklist_token(jti, expires_at)

    with pytest.raises(BadRequestError, match="(?i)revoked"):
        await auth_svc.verify_refresh_token(token)


# 8.3 — verify_refresh_token accepts a non-blacklisted token
async def test_verify_refresh_token_accepts_valid(auth_svc: AuthService):
    user = User.new(email="u@example.com", password_hash="hash", role=UserRole.STAFF)
    await auth_svc._dao.create(user)

    token = auth_svc.create_refresh_token(user)
    verified = await auth_svc.verify_refresh_token(token)
    assert verified.id == user.id


# 8.4 — change_password succeeds and clears must_change_password
async def test_change_password_success(auth_svc: AuthService):
    hashed = hash_password("old_pass")
    user = User.new(email="u@example.com", password_hash=hashed, role=UserRole.STAFF)
    user.must_change_password = True
    await auth_svc._dao.create(user)

    await auth_svc.change_password(user, "old_pass", "new_pass")

    updated = await auth_svc._dao.get_by_id(user.id)
    assert updated is not None
    assert verify_password("new_pass", updated.password_hash)
    assert updated.must_change_password is False


# 8.5 — change_password raises ValueError with wrong current password
async def test_change_password_wrong_current(auth_svc: AuthService):
    hashed = hash_password("correct")
    user = User.new(email="u@example.com", password_hash=hashed, role=UserRole.STAFF)
    await auth_svc._dao.create(user)

    with pytest.raises(BadRequestError, match="(?i)incorrect"):
        await auth_svc.change_password(user, "wrong", "new_pass")
