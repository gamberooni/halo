from __future__ import annotations

import asyncio

import click

from booking_agent.domain.auth.dao import UserDAO
from booking_agent.domain.auth.models import User, UserRole
from booking_agent.domain.auth.service import hash_password
from booking_agent.infrastructure.database import Database
from booking_agent.settings import settings


@click.command()
@click.option("--email", prompt=True, help="Admin email address")
@click.option("--password", prompt=True, hide_input=True, help="Admin password")
@click.option("--employee-id", default=None, help="Optional employee ID to link")
def create_admin_user(email: str, password: str, employee_id: str | None) -> None:
    """Create an admin user for the dashboard."""
    asyncio.run(_create(email, password, employee_id))


async def _create(email: str, password: str, employee_id: str | None) -> None:
    db = Database(settings.postgres.dsn)
    db.connect()

    try:
        async with db.session() as session:
            dao = UserDAO(session=session)

            existing = await dao.get_by_email(email)
            if existing is not None:
                click.echo(f"User with email '{email}' already exists.")
                return

            hashed = hash_password(password)
            user = User.new(
                email=email,
                password_hash=hashed,
                role=UserRole.ADMIN,
                employee_id=employee_id,
            )
            await dao.create(user)
            click.echo(f"Admin user created: {email} (id: {user.id[:8]}...)")
    finally:
        await db.close()
