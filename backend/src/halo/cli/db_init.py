from __future__ import annotations

import subprocess
import sys
from urllib.parse import urlparse, urlunparse

import click
import sqlalchemy as sa

from halo.settings import settings


@click.command("db-init")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
def db_init(yes: bool) -> None:
    """Drop the entire database and recreate it via alembic upgrade head."""
    if not yes:
        click.confirm(
            "This will permanently destroy all data. Continue?",
            abort=True,
        )

    dsn = settings.postgres.dsn
    # Strip +asyncpg driver suffix so psycopg2 (sync) can connect
    sync_dsn = dsn.replace("+asyncpg", "")
    parsed = urlparse(sync_dsn)
    db_name = parsed.path.lstrip("/")

    # Build admin DSN pointing at template1 — same host/user/password, different DB
    admin_dsn = urlunparse(parsed._replace(path="/template1"))

    click.echo(f"── Dropping database '{db_name}' ──────────────────────────")
    engine = sa.create_engine(admin_dsn, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(
            sa.text(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = :db AND pid <> pg_backend_pid()"
            ),
            {"db": db_name},
        )
        quoted = sa.quoted_name(db_name, False)
        conn.execute(sa.text(f"DROP DATABASE IF EXISTS {quoted}"))
        click.echo("  dropped")
        conn.execute(sa.text(f"CREATE DATABASE {quoted}"))
        click.echo("  created")
    engine.dispose()

    click.echo("\n── Applying migrations (alembic upgrade head) ────────────")
    result = subprocess.run(["uv", "run", "alembic", "upgrade", "head"])
    if result.returncode != 0:
        click.echo("  ERROR: alembic upgrade failed", err=True)
        sys.exit(result.returncode)

    click.echo("\n✓ Database initialised.")
