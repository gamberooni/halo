from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC

import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.auth._password import hash_password, verify_password
from halo.domain.auth.dao import UserDAO
from halo.domain.auth.models import User
from halo.infrastructure.orm import TokenBlacklist as TokenBlacklistORM
from halo.settings import settings


def get_token_jti_exp(token: str) -> tuple[str, datetime] | None:
    try:
        payload = jwt.decode(
            token,
            settings.auth.secret_key,
            algorithms=[settings.auth.algorithm],
            options={"verify_exp": False},
        )
    except jwt.InvalidTokenError:
        return None
    jti = payload.get("jti")
    exp = payload.get("exp")
    if jti is None or exp is None:
        return None
    return jti, datetime.fromtimestamp(exp, tz=UTC)


@dataclass
class AuthService:
    """Handles user authentication, JWT token lifecycle, and password changes."""

    session: AsyncSession
    _dao: UserDAO = field(init=False)

    def __post_init__(self) -> None:
        self._dao = UserDAO(self.session)

    async def authenticate(self, email: str, password: str) -> User:
        user = await self._dao.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        if not user.is_active:
            raise ValueError("Invalid email or password")
        return user

    def create_access_token(self, user: User) -> str:
        expire = datetime.now(UTC) + timedelta(minutes=settings.auth.access_token_expire_minutes)
        payload = {
            "sub": user.id,
            "email": user.email,
            "role": user.role,
            "exp": expire,
            "type": "access",
            "jti": str(uuid.uuid4()),
        }
        return jwt.encode(payload, settings.auth.secret_key, algorithm=settings.auth.algorithm)

    def create_refresh_token(self, user: User) -> str:
        expire = datetime.now(UTC) + timedelta(days=settings.auth.refresh_token_expire_days)
        payload = {
            "sub": user.id,
            "exp": expire,
            "type": "refresh",
            "jti": str(uuid.uuid4()),
        }
        return jwt.encode(payload, settings.auth.secret_key, algorithm=settings.auth.algorithm)

    async def blacklist_token(self, jti: str, expires_at: datetime) -> None:
        entry = TokenBlacklistORM(jti=jti, expires_at=expires_at)
        self.session.add(entry)
        await self.session.commit()

    async def verify_access_token(self, token: str) -> User:
        try:
            payload = jwt.decode(
                token, settings.auth.secret_key, algorithms=[settings.auth.algorithm]
            )
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired") from None
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token") from None

        if payload.get("type") != "access":
            raise ValueError("Invalid token type")

        jti = payload.get("jti")
        if jti is not None:
            result = await self.session.execute(
                select(TokenBlacklistORM).where(
                    TokenBlacklistORM.jti == jti,
                    TokenBlacklistORM.expires_at > datetime.now(UTC),
                )
            )
            if result.scalar_one_or_none() is not None:
                raise ValueError("Token has been revoked")

        user_id = payload.get("sub")
        if user_id is None:
            raise ValueError("Invalid token payload")

        user = await self._dao.get_by_id(user_id)
        if user is None:
            raise ValueError("User not found")
        return user

    async def verify_refresh_token(self, token: str) -> User:
        try:
            payload = jwt.decode(
                token, settings.auth.secret_key, algorithms=[settings.auth.algorithm]
            )
        except jwt.ExpiredSignatureError:
            raise ValueError("Refresh token has expired") from None
        except jwt.InvalidTokenError:
            raise ValueError("Invalid refresh token") from None

        if payload.get("type") != "refresh":
            raise ValueError("Invalid token type")

        jti = payload.get("jti")
        if jti is not None:
            result = await self.session.execute(
                select(TokenBlacklistORM).where(
                    TokenBlacklistORM.jti == jti,
                    TokenBlacklistORM.expires_at > datetime.now(UTC),
                )
            )
            if result.scalar_one_or_none() is not None:
                raise ValueError("Token has been revoked")

        user_id = payload.get("sub")
        if user_id is None:
            raise ValueError("Invalid token payload")

        user = await self._dao.get_by_id(user_id)
        if user is None:
            raise ValueError("User not found")
        return user

    async def change_password(self, user: User, current_password: str, new_password: str) -> None:
        if not verify_password(current_password, user.password_hash):
            raise ValueError("Current password is incorrect")
        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        await self._dao.update(user)

    async def reset_password(self, user_id: str, new_password: str) -> None:
        user = await self._dao.get_by_id(user_id)
        if user is None:
            raise ValueError(f"User {user_id} not found")
        user.password_hash = hash_password(new_password)
        user.must_change_password = True
        await self._dao.update(user)
