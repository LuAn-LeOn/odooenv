from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from odooenv.commands.common import load_registered_environment
from odooenv.core.docker import inspect_container

console = Console()


def status(name: str = typer.Argument(..., help="Registered environment name.")) -> None:
    """Show the Docker status of a registered Odoo environment."""
    try:
        env = load_registered_environment(name)
    except RuntimeError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    table = Table(title=f"Environment status · {env.name}")
    table.add_column("Service", style="bold")
    table.add_column("Container")
    table.add_column("Status")
    table.add_column("Health")

    for service, container in (("Odoo", f"{env.name}-odoo"), ("PostgreSQL", f"{env.name}-db")):
        state = inspect_container(container)
        if state is None:
            table.add_row(service, container, "not created", "—")
        else:
            style = "green" if state.running else "yellow"
            table.add_row(service, container, f"[{style}]{state.status}[/{style}]", state.health or "—")

    console.print(table)
    console.print(f"Odoo URL: [cyan]http://localhost:{env.http_port}[/cyan]")
    if env.postgres_exposed:
        console.print(f"PostgreSQL: [cyan]localhost:{env.postgres_port}[/cyan]")
