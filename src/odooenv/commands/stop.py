from __future__ import annotations

import typer
from rich.console import Console

from odooenv.commands.common import load_registered_environment
from odooenv.core.docker import compose_stop

console = Console()


def stop(name: str = typer.Argument(..., help="Registered environment name.")) -> None:
    """Stop a registered Odoo environment without deleting its data."""
    try:
        env = load_registered_environment(name)
    except RuntimeError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    with console.status(f"Stopping [bold]{env.name}[/bold]..."):
        result = compose_stop(env.path)
    if not result.ok:
        console.print(f"[red]✗ {result.message}[/red]")
        if result.details:
            console.print(result.details)
        raise typer.Exit(code=1)
    console.print(f"[green]✓ {env.name} stopped.[/green]")
