from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from halo.domain.auth._password import hash_password
from halo.domain.auth.models import User, UserRole
from halo.exceptions import NotFoundError
from halo.infrastructure.orm import Employee as EmployeeORM
from halo.infrastructure.orm import EmployeeOutlet as EmployeeOutletORM
from halo.infrastructure.orm import TokenBlacklist as TokenBlacklistORM
from halo.infrastructure.orm import User as UserORM


@dataclass
class UserDAO:
    """CRUD operations for user accounts."""

    session: AsyncSession

    async def create(self, user: User) -> User:
        self.session.add(user.to_orm())
        await self.session.commit()
        return user

    async def create_user(
        self,
        email: str,
        password: str,
        role: UserRole,
        employee_id: str | None = None,
    ) -> User:
        user = User.new(
            email=email,
            password_hash=hash_password(password),
            role=role,
            employee_id=employee_id,
        )
        self.session.add(user.to_orm())
        await self.session.commit()
        return user

    async def get_by_id(self, user_id: str) -> User | None:
        result = await self.session.execute(
            select(UserORM, EmployeeORM.name)
            .outerjoin(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
            .where(UserORM.id == user_id)
        )
        row = result.one_or_none()
        if row is None:
            return None
        user_row, employee_name = row
        user = _from_row(user_row)
        user.employee_name = employee_name
        if user.employee_id:
            outlets_result = await self.session.execute(
                select(EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id == user.employee_id
                )
            )
            user.outlet_ids = [oid for (oid,) in outlets_result.all()]
        return user

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(UserORM, EmployeeORM.name)
            .outerjoin(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
            .where(UserORM.email == email)
        )
        row = result.one_or_none()
        if row is None:
            return None
        user_row, employee_name = row
        user = _from_row(user_row)
        user.employee_name = employee_name
        if user.employee_id:
            outlets_result = await self.session.execute(
                select(EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id == user.employee_id
                )
            )
            user.outlet_ids = [oid for (oid,) in outlets_result.all()]
        return user

    async def list_all(self) -> list[User]:
        result = await self.session.execute(
            select(UserORM, EmployeeORM.name)
            .outerjoin(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
            .order_by(UserORM.created_at)
        )
        rows = result.all()
        users = []
        employee_ids_to_fetch: set[str] = set()
        for user_row, employee_name in rows:
            user = _from_row(user_row)
            user.employee_name = employee_name
            if user.employee_id:
                employee_ids_to_fetch.add(user.employee_id)
            users.append(user)

        if employee_ids_to_fetch:
            outlets_result = await self.session.execute(
                select(EmployeeOutletORM.employee_id, EmployeeOutletORM.outlet_id).where(
                    EmployeeOutletORM.employee_id.in_(employee_ids_to_fetch)
                )
            )
            outlet_map: dict[str, list[str]] = {}
            for eid, oid in outlets_result.all():
                outlet_map.setdefault(eid, []).append(oid)
            for user in users:
                if user.employee_id and user.employee_id in outlet_map:
                    user.outlet_ids = outlet_map[user.employee_id]

        return users

    async def update(self, user: User) -> User:
        row = await self.session.get(UserORM, user.id)
        if row is None:
            raise NotFoundError(f"User {user.id} not found")
        row.email = user.email
        row.password_hash = user.password_hash
        row.role = user.role
        row.employee_id = user.employee_id
        row.is_active = user.is_active
        row.must_change_password = user.must_change_password
        await self.session.commit()
        return user

    async def deactivate(self, user_id: str) -> None:
        row = await self.session.get(UserORM, user_id)
        if row is None:
            raise NotFoundError(f"User {user_id} not found")
        row.is_active = False
        await self.session.commit()

    async def reactivate(self, user_id: str) -> None:
        row = await self.session.get(UserORM, user_id)
        if row is None:
            raise NotFoundError(f"User {user_id} not found")
        row.is_active = True
        await self.session.commit()

    async def delete(self, user_id: str) -> None:
        row = await self.session.get(UserORM, user_id)
        if row is None:
            raise NotFoundError(f"User {user_id} not found")
        await self.session.delete(row)
        await self.session.commit()


def _from_row(row: UserORM) -> User:
    return User(
        id=row.id,
        email=row.email,
        password_hash=row.password_hash,
        role=UserRole(row.role),
        employee_id=row.employee_id,
        is_active=row.is_active,
        must_change_password=row.must_change_password,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@dataclass
class TokenBlacklistDAO:
    """Query operations for the token blacklist."""

    session: AsyncSession

    async def is_blacklisted(self, jti: str) -> bool:
        """Return True if the given JTI exists in the blacklist and has not expired."""
        result = await self.session.execute(
            select(TokenBlacklistORM).where(
                TokenBlacklistORM.jti == jti,
                TokenBlacklistORM.expires_at > datetime.now(UTC),
            )
        )
        return result.scalar_one_or_none() is not None

    async def blacklist(self, jti: str, expires_at: datetime) -> None:
        """Add a token JTI to the blacklist."""
        self.session.add(TokenBlacklistORM(jti=jti, expires_at=expires_at))
        await self.session.commit()
