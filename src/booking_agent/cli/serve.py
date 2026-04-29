from __future__ import annotations

import click
import uvicorn


@click.command()
@click.option("--host", default="0.0.0.0", help="Bind host")
@click.option("--port", default=8000, type=int, help="Bind port")
def serve(host: str, port: int) -> None:
    """Start the Booking Agent HTTP server."""
    uvicorn.run(
        "booking_agent.api.app:create_app",
        factory=True,
        host=host,
        port=port,
    )
