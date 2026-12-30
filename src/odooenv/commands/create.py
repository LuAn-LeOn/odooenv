from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from odooenv.core.compatibility import supported_odoo_versions
from odooenv.core.docker import (
    check_compose,
    check_docker_engine,
    check_docker_installed,
    compose_up,
    find_environment_resources,
    pull_compose_images,
    validate_compose,
    wait_for_container_health,
    wait_for_http,
)
from odooenv.core.environment import build_environment_plan, default_workspace, validate_environment_name
from odooenv.core.registry import EnvironmentRegistry
from odooenv.core.ports import get_docker_port_reservations, is_port_available
from odooenv.generators import create_environment_files

console = Console()


def _registered_path(entry: dict | None) -> Path | None:
    if not entry:
        return None
    value = entry.get("path")
    if not isinstance(value, str) or not value.strip():
        return None
    return Path(value).expanduser()


def _can_reuse_registered_name(registry: EnvironmentRegistry, name: str) -> bool:
    entry = registry.get(name)
    path = _registered_path(entry)

    if path is not None and path.exists():
        console.print(f"[red]✗ An environment named '{name}' already exists at {path}.[/red]")
        return False

    console.print(f"[yellow]⚠ Found a stale registry entry for '{name}'.[/yellow]")
    if path is not None:
        console.print(f"  Registered path: [cyan]{path}[/cyan]")
        console.print("  Directory status: [yellow]missing[/yellow]")
    else:
        console.print("  Registered path: [yellow]missing from metadata[/yellow]")

    try:
        resources = find_environment_resources(name)
    except RuntimeError as exc:
        console.print(
            "[red]✗ The project directory is missing, but Docker resources could not be verified.[/red]"
        )
        console.print(f"  {exc}")
        console.print(
            "  OdooEnv will not remove the registry entry automatically to avoid reusing "
            "a name that may still own Docker resources."
        )
        return False

    if resources.exists:
        console.print(
            "[red]✗ Docker resources still exist for this environment. "
            "The name will not be reused automatically.[/red]"
        )
        if resources.containers:
            console.print(f"  Containers: {', '.join(resources.containers)}")
        if resources.volumes:
            console.print(f"  Volumes: {', '.join(resources.volumes)}")
        if resources.networks:
            console.print(f"  Networks: {', '.join(resources.networks)}")
        return False

    registry.remove(name)
    console.print("[green]✓ No Docker resources remain.[/green]")
    console.print("[green]✓ Stale registry entry removed automatically.[/green]")
    console.print(f"[green]✓ The name '{name}' can be reused.[/green]")
    return True


def _prompt_name(registry: EnvironmentRegistry) -> str:
    while True:
        raw = typer.prompt("Environment name")
        try:
            name = validate_environment_name(raw)
        except ValueError as exc:
            console.print(f"[red]✗ {exc}[/red]")
            continue

        if registry.exists(name) and not _can_reuse_registered_name(registry, name):
            continue
        return name


def _prompt_version() -> str:
    versions = supported_odoo_versions()
    console.print("\n[bold]Odoo Community version[/bold]")
    for index, version in enumerate(versions, start=1):
        console.print(f"  {index}. Odoo {version}")

    while True:
        selection = typer.prompt("Select version", default="1")
        if selection.isdigit() and 1 <= int(selection) <= len(versions):
            return versions[int(selection) - 1]
        console.print("[red]✗ Select one of the listed numbers.[/red]")


def _print_plan(plan) -> None:
    table = Table(title="Environment plan", show_header=False)
    table.add_column("Setting", style="bold")
    table.add_column("Value")
    table.add_row("Name", plan.name)
    table.add_row("Directory", str(plan.path))
    table.add_row("Odoo", plan.odoo_version)
    table.add_row("Image", plan.odoo_image)
    table.add_row("PostgreSQL", plan.postgres_version)
    table.add_row("PostgreSQL image", plan.postgres_image)
    console.print("\n", table)

    ports = Table(title="Host → container port allocation")
    ports.add_column("Service", style="bold")
    ports.add_column("Host", justify="right")
    ports.add_column("Container", justify="right")
    ports.add_column("Access")
    ports.add_row("Odoo HTTP", str(plan.http_port), "8069", f"http://localhost:{plan.http_port}")
    ports.add_row("Odoo longpolling", str(plan.longpolling_port), "8071", "Published")
    ports.add_row("Odoo gevent/websocket", str(plan.gevent_port), "8072", "Published")
    if plan.postgres_exposed:
        ports.add_row("PostgreSQL", str(plan.postgres_port), "5432", "DBeaver / pgAdmin")
    else:
        ports.add_row("PostgreSQL", "—", "5432", "Docker network only")
    console.print(ports)


def create(
    workspace: Path | None = typer.Option(
        None,
        "--workspace",
        help="Base directory where Odoo environments will be created.",
        file_okay=False,
        dir_okay=True,
    ),
    plan_only: bool = typer.Option(
        False,
        "--plan-only",
        help="Show the environment plan without creating files.",
    ),
    no_start: bool = typer.Option(
        False,
        "--no-start",
        help="Create and register the environment without starting Docker.",
    ),
) -> None:
    """Create a local Odoo Community environment definition."""
    console.print(Panel.fit("[bold]Create Odoo Environment[/bold]", border_style="cyan"))

    registry = EnvironmentRegistry()
    name = _prompt_name(registry)
    version = _prompt_version()

    expose_postgres = typer.confirm(
        "Expose PostgreSQL to the host for DBeaver/pgAdmin/DataGrip?",
        default=True,
    )

    try:
        docker_reservations = get_docker_port_reservations()
    except RuntimeError as exc:
        console.print(f"[red]✗ Cannot safely allocate ports: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    if docker_reservations:
        existing = Table(title="Existing Docker host port reservations (running and stopped)")
        existing.add_column("Host port", justify="right")
        existing.add_column("Container")
        existing.add_column("Status")
        existing.add_column("Container port")
        # Show relevant configured mappings, not every other unrelated service.
        for reservation in docker_reservations:
            existing.add_row(str(reservation.port), reservation.container,
                             reservation.status, reservation.container_port)
        console.print(existing)
    else:
        console.print("[green]✓ No existing Docker host port reservations found.[/green]")

    try:
        plan = build_environment_plan(
        name=name,
        odoo_version=version,
        postgres_exposed=expose_postgres,
            workspace=workspace or default_workspace(),
            docker_reservations=docker_reservations,
        )
    except (RuntimeError, ValueError) as exc:
        console.print(f"[red]✗ Unable to allocate ports: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    reasons = {item.port: item for item in docker_reservations}
    for label, preferred, assigned in (
        ("Odoo HTTP", 8069, plan.http_port),
        ("Odoo longpolling", 8071, plan.longpolling_port),
        ("Odoo gevent", 8072, plan.gevent_port),
        ("PostgreSQL", 5432, plan.postgres_port),
    ):
        if assigned is None:
            continue
        if preferred in reasons:
            item = reasons[preferred]
            console.print(
                f"[yellow]⚠ {label}: host port {preferred} reserved by "
                f"{item.container} ({item.status}); assigned {assigned}.[/yellow]"
            )
        elif not is_port_available(preferred):
            console.print(
                f"[yellow]⚠ {label}: host port {preferred} occupied; "
                f"assigned {assigned}.[/yellow]"
            )
    _print_plan(plan)

    if plan_only:
        console.print("\n[yellow]Plan only:[/yellow] no files or containers were created.")
        return

    if not typer.confirm("Create these environment files?", default=True):
        console.print("[yellow]Creation cancelled.[/yellow]")
        return

    try:
        generated = create_environment_files(plan)
        registry.register(plan.name, plan.to_dict())
    except (OSError, RuntimeError) as exc:
        console.print(f"[red]✗ Unable to create environment: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    console.print("\n[green]✓ Environment files created successfully.[/green]")
    console.print(f"[green]✓ Registered as '{plan.name}'.[/green]")

    created = Table(title="Created files", show_header=False)
    created.add_column("Item", style="bold")
    created.add_column("Path")
    created.add_row("Compose", str(plan.path / "compose.yml"))
    created.add_row("Environment", str(plan.path / ".env"))
    created.add_row("Odoo config", str(plan.path / "config" / "odoo.conf"))
    created.add_row("Custom addons", str(plan.path / "addons"))
    console.print(created)

    console.print("\n[bold]PostgreSQL connection[/bold]")
    if plan.postgres_exposed:
        console.print("Host: [cyan]localhost[/cyan]")
        console.print(f"Port: [cyan]{plan.postgres_port}[/cyan]")
        console.print("Database: [cyan]postgres[/cyan]")
        console.print(f"User: [cyan]{generated.postgres_user}[/cyan]")
        console.print("Password: stored in [cyan].env[/cyan]")
    else:
        console.print("PostgreSQL is available only inside the Docker network.")

    console.print("\n[bold]Odoo[/bold]")
    console.print(f"URL: [cyan]http://localhost:{plan.http_port}[/cyan]")
    console.print("Master password: stored in [cyan].env[/cyan] as ODOO_ADMIN_PASSWORD")

    if no_start:
        console.print("\n[yellow]Docker start skipped (--no-start).[/yellow]")
        console.print(f"Start later with: [cyan]odooenv start {plan.name}[/cyan]")
        return

    checks = [check_docker_installed(), check_docker_engine(), check_compose()]
    failed = next((item for item in checks if not item.ok), None)
    if failed:
        console.print(f"\n[red]✗ {failed.message}[/red]")
        if failed.details:
            console.print(failed.details)
        console.print(
            f"[yellow]Files were preserved and the environment remains registered.[/yellow] "
            f"After fixing Docker, run: [cyan]odooenv start {plan.name}[/cyan]"
        )
        raise typer.Exit(code=1)

    with console.status("Validating Docker Compose configuration..."):
        validation = validate_compose(plan.path)
    if not validation.ok:
        console.print(f"[red]✗ {validation.message}[/red]")
        if validation.details:
            console.print(validation.details)
        console.print(f"Inspect the files in: [cyan]{plan.path}[/cyan]")
        raise typer.Exit(code=1)
    console.print("[green]✓ Docker Compose configuration valid.[/green]")

    with console.status("Preparing Docker images (this may take a few minutes the first time)..."):
        pull = pull_compose_images(plan.path)
    if not pull.ok:
        console.print(f"[red]✗ {pull.message}[/red]")
        if pull.details:
            console.print(pull.details)
        console.print(f"Retry later with: [cyan]odooenv start {plan.name}[/cyan]")
        raise typer.Exit(code=1)
    console.print("[green]✓ Docker images ready.[/green]")

    with console.status("Starting PostgreSQL and Odoo..."):
        started = compose_up(plan.path)
    if not started.ok:
        console.print(f"[red]✗ {started.message}[/red]")
        if started.details:
            console.print(started.details)
        console.print(f"Check logs with: [cyan]odooenv logs {plan.name}[/cyan]")
        raise typer.Exit(code=1)
    console.print("[green]✓ Docker services created and started.[/green]")

    with console.status("Waiting for PostgreSQL to become healthy..."):
        database = wait_for_container_health(f"{plan.name}-db", timeout=120)
    if not database.ok:
        console.print(f"[red]✗ {database.message}[/red]")
        if database.details:
            console.print(database.details)
        console.print(f"Check logs with: [cyan]odooenv logs {plan.name} --service db[/cyan]")
        raise typer.Exit(code=1)
    console.print("[green]✓ PostgreSQL is healthy.[/green]")

    with console.status("Waiting for Odoo HTTP endpoint..."):
        http = wait_for_http(
            f"http://localhost:{plan.http_port}",
            timeout=180,
            container_name=f"{plan.name}-odoo",
        )
    if not http.ok:
        console.print(f"[red]✗ {http.message}[/red]")
        if http.details:
            console.print(http.details)
        console.print(f"Check logs with: [cyan]odooenv logs {plan.name} --service odoo[/cyan]")
        raise typer.Exit(code=1)
    console.print("[green]✓ Odoo is responding.[/green]")

    console.print("\n[bold green]Environment ready![/bold green]")
    console.print(f"Odoo: [cyan]http://localhost:{plan.http_port}[/cyan]")
    if plan.postgres_exposed:
        console.print(f"PostgreSQL: [cyan]localhost:{plan.postgres_port}[/cyan]")
    console.print(f"Status: [cyan]odooenv status {plan.name}[/cyan]")
    console.print(f"Logs: [cyan]odooenv logs {plan.name}[/cyan]")
