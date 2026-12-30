from __future__ import annotations

import sys
from dataclasses import dataclass

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from odooenv.core.docker import (
    check_compose,
    check_docker_engine,
    check_docker_installed,
)
from odooenv.core.platform import get_platform_info, get_user_config_dir
from odooenv.core.ports import find_free_port, is_port_available
from odooenv.core.registry import EnvironmentRegistry

console = Console()


@dataclass
class DoctorItem:
    area: str
    ok: bool
    check: str
    detail: str


def doctor() -> None:
    """Check whether the computer is ready to create Odoo environments."""
    console.print(Panel.fit("[bold]OdooEnv Doctor[/bold]", border_style="cyan"))

    items: list[DoctorItem] = []

    platform_info = get_platform_info()
    supported_os = platform_info.system in {"Linux", "Windows", "Darwin"}
    items.append(
        DoctorItem(
            "System",
            supported_os,
            "Operating system",
            f"{platform_info.display_name} ({platform_info.machine})",
        )
    )

    python_ok = sys.version_info >= (3, 11)
    items.append(
        DoctorItem(
            "System",
            python_ok,
            "Python",
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        )
    )

    docker_installed = check_docker_installed()
    items.append(
        DoctorItem(
            "Docker",
            docker_installed.ok,
            "Docker CLI",
            docker_installed.details or docker_installed.message,
        )
    )

    if docker_installed.ok:
        docker_engine = check_docker_engine()
        compose = check_compose()
    else:
        from odooenv.core.docker import CheckResult

        docker_engine = CheckResult(False, "Skipped because Docker CLI is unavailable.")
        compose = CheckResult(False, "Skipped because Docker CLI is unavailable.")

    items.append(
        DoctorItem(
            "Docker",
            docker_engine.ok,
            "Docker Engine",
            docker_engine.details or docker_engine.message,
        )
    )
    items.append(
        DoctorItem(
            "Docker",
            compose.ok,
            "Docker Compose",
            compose.details or compose.message,
        )
    )

    for label, preferred in (
        ("Odoo HTTP", 8069),
        ("Odoo gevent", 8072),
        ("PostgreSQL host", 5432),
    ):
        if is_port_available(preferred):
            detail = f"{preferred} available"
            ok = True
        else:
            alternative = find_free_port(preferred + 1)
            detail = f"{preferred} occupied; next available: {alternative}"
            ok = True

        items.append(DoctorItem("Ports", ok, label, detail))

    registry = EnvironmentRegistry()
    try:
        environment_count = registry.count()
        registry_ok = True
        registry_detail = f"{get_user_config_dir()} · {environment_count} registered environment(s)"
    except RuntimeError as exc:
        registry_ok = False
        registry_detail = str(exc)

    items.append(DoctorItem("OdooEnv", registry_ok, "Local registry", registry_detail))

    table = Table(show_header=True, header_style="bold")
    table.add_column("Status", width=7)
    table.add_column("Area", width=10)
    table.add_column("Check", width=18)
    table.add_column("Detail")

    for item in items:
        status = "[green]✓ OK[/green]" if item.ok else "[red]✗ FAIL[/red]"
        table.add_row(status, item.area, item.check, item.detail)

    console.print(table)

    critical_checks = [
        supported_os,
        python_ok,
        docker_installed.ok,
        docker_engine.ok,
        compose.ok,
        registry_ok,
    ]

    if all(critical_checks):
        console.print("\n[bold green]✓ Your computer is ready to create Odoo environments.[/bold green]")
        raise typer.Exit(code=0)

    console.print("\n[bold red]✗ OdooEnv found one or more blocking problems.[/bold red]")
    console.print("Fix the failed checks above and run [bold]odooenv doctor[/bold] again.")
    raise typer.Exit(code=1)
