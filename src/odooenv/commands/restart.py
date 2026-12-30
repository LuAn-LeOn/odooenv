from __future__ import annotations

import typer
from rich.console import Console

from odooenv.commands.common import load_registered_environment
from odooenv.core.docker import compose_restart, wait_for_container_health, wait_for_http

console = Console()


def restart(name: str = typer.Argument(..., help="Registered environment name.")) -> None:
    """Restart a registered Odoo environment."""
    try:
        env = load_registered_environment(name)
    except RuntimeError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    with console.status(f"Restarting [bold]{env.name}[/bold]..."):
        result = compose_restart(env.path)
    if not result.ok:
        console.print(f"[red]✗ {result.message}[/red]")
        if result.details:
            console.print(result.details)
        raise typer.Exit(code=1)

    db = wait_for_container_health(f"{env.name}-db")
    http = wait_for_http(f"http://localhost:{env.http_port}") if db.ok else db
    if not db.ok or not http.ok:
        console.print(f"[red]✗ {db.message if not db.ok else http.message}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]✓ {env.name} restarted successfully.[/green]")
