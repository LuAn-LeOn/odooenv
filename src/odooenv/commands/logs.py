from __future__ import annotations

import typer
from rich.console import Console

from odooenv.commands.common import load_registered_environment
from odooenv.core.docker import compose_logs

console = Console()


def logs(
    name: str = typer.Argument(..., help="Registered environment name."),
    service: str | None = typer.Option(None, "--service", "-s", help="odoo or db"),
    tail: int = typer.Option(100, "--tail", min=1, max=5000, help="Number of log lines."),
) -> None:
    """Show recent logs for a registered environment."""
    if service not in {None, "odoo", "db"}:
        raise typer.BadParameter("--service must be 'odoo' or 'db'.")
    try:
        env = load_registered_environment(name)
    except RuntimeError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    result = compose_logs(env.path, service=service, tail=tail)
    if not result.ok:
        console.print(f"[red]✗ {result.message}[/red]")
        if result.details:
            console.print(result.details)
        raise typer.Exit(code=1)
    console.print(result.details or "")
