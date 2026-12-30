from typing import Optional

import typer
from rich.console import Console

from odooenv import __version__
from odooenv.commands.create import create
from odooenv.commands.doctor import doctor
from odooenv.commands.logs import logs
from odooenv.commands.restart import restart
from odooenv.commands.start import start
from odooenv.commands.status import status
from odooenv.commands.stop import stop

app = typer.Typer(
    name="odooenv",
    help="Create and manage local Odoo Community development environments.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()

app.command()(doctor)
app.command()(create)
app.command()(start)
app.command()(stop)
app.command()(restart)
app.command()(status)
app.command()(logs)


def version_callback(value: bool) -> None:
    if value:
        console.print(f"OdooEnv [bold]{__version__}[/bold]")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        "-V",
        help="Show OdooEnv version.",
        callback=version_callback,
        is_eager=True,
    ),
) -> None:
    """OdooEnv command line interface."""
