from __future__ import annotations

import asyncio
from datetime import datetime, tzinfo

import click
from pydantic_ai.messages import ModelMessage
from zoneinfo import ZoneInfo

from booking_agent.agent import create_agent
from booking_agent.cli.seed import seed
from booking_agent.cli.serve import serve
from booking_agent.cli.create_admin import create_admin_user
from booking_agent.cli.db_init import db_init
from booking_agent.deps import BookingDeps
from booking_agent.domain.appointments.service import AppointmentService
from booking_agent.domain.availability.service import AvailabilityService
from booking_agent.domain.smart_booking.service import SmartBookingService
from booking_agent.infrastructure.database import Database
from booking_agent.settings import settings


@click.group(invoke_without_command=True)
@click.option("-m", "--message", help="Send a single message and exit")
@click.option("--dry-run", is_flag=True, help="Preview changes without persisting")
@click.pass_context
def cli(ctx: click.Context, message: str | None, dry_run: bool) -> None:
    """Booking Agent — AI-powered appointment scheduling."""
    if ctx.invoked_subcommand is None:
        asyncio.run(_run(message, dry_run))


cli.add_command(seed)
cli.add_command(serve)
cli.add_command(create_admin_user)
cli.add_command(db_init)


async def _run(message: str | None, dry_run: bool) -> None:
    tz = ZoneInfo(settings.timezone)
    today_str = datetime.now(tz).strftime("%A, %B %d, %Y")

    db = Database(settings.postgres.dsn)
    db.connect()

    try:
        agent = create_agent(
            config=settings.chat_model_config,
            shop_name=settings.shop_name,
            today_date=today_str,
            timezone=settings.timezone,
            dry_run=dry_run,
        )

        _print_banner(settings.chat_model_config.model, settings.timezone, dry_run)

        if message:
            async with db.session() as session:
                deps = _build_deps(session, tz, dry_run)
                await _run_once(message, agent, deps)
        else:
            await _run_repl(agent, db, tz, dry_run)
    finally:
        await db.close()


def _build_deps(session, tz: tzinfo, dry_run: bool) -> BookingDeps:
    booking_svc = AppointmentService(session=session)
    avail_svc = AvailabilityService(session=session)
    smart_svc = SmartBookingService(session=session)
    return BookingDeps(
        booking=booking_svc,
        availability=avail_svc,
        smart_booking=smart_svc,
        session=session,
        dry_run=dry_run,
        timezone=tz,
    )


def _print_banner(model: str, timezone: str, is_dry_run: bool) -> None:
    parts = [f"Booking Agent | Timezone: {timezone} | Model: {model}"]
    if is_dry_run:
        parts.append("DRY RUN MODE — changes will not be persisted")
    click.echo("\n".join(parts))
    click.echo()


async def _run_once(message: str, agent, deps: BookingDeps) -> None:
    result = await agent.run(message, deps=deps)
    click.echo(result.output)


async def _run_repl(agent, db, tz: tzinfo, dry_run: bool) -> None:
    history: list[ModelMessage] = []

    while True:
        try:
            user_input = click.prompt("> ", prompt_suffix="").strip()
        except (EOFError, KeyboardInterrupt):
            click.echo("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            click.echo("Goodbye!")
            break

        try:
            async with db.session() as session:
                deps = _build_deps(session, tz, dry_run)
                result = await agent.run(user_input, deps=deps, message_history=history)
                click.echo(f"\n{result.output}\n")
                history = result.all_messages()
        except Exception as e:
            click.echo(f"\nError: {e}\n")
