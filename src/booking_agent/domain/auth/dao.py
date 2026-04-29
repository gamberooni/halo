from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from booking_agent.domain.auth._password import hash_password
from booking_agent.domain.auth.models import User, UserRole
from booking_agent.infrastructure.orm import Employee as EmployeeORM
from booking_agent.infrastructure.orm import User as UserORM


@dataclass
class UserDAO:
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
        return user

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(UserORM).where(UserORM.email == email)
        )
        row = result.scalar_one_or_none()
        return _from_row(row) if row else None

    async def list_all(self) -> list[User]:
        result = await self.session.execute(
            select(UserORM, EmployeeORM.name)
            .outerjoin(EmployeeORM, UserORM.employee_id == EmployeeORM.id)
            .order_by(UserORM.created_at)
        )
        users = []
        for user_row, employee_name in result.all():
            user = _from_row(user_row)
            user.employee_name = employee_name
            users.append(user)
        return users

    async def update(self, user: User) -> User:
        row = await self.session.get(UserORM, user.id)
        if row is None:
            raise ValueError(f"User {user.id} not found")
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
            raise ValueError(f"User {user_id} not found")
        row.is_active = False
        await self.session.commit()

    async def delete(self, user_id: str) -> None:
        row = await self.session.get(UserORM, user_id)
        if row is None:
            raise ValueError(f"User {user_id} not found")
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
