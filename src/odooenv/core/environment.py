from __future__ import annotations

import re
from pathlib import Path

from odooenv.core.compatibility import get_compatibility
from odooenv.core.ports import DockerPortReservation, find_free_port, get_docker_port_reservations
from odooenv.models.environment import Environment

_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$")


def default_workspace() -> Path:
    return Path.home() / "OdooEnv"


def validate_environment_name(name: str) -> str:
    normalized = name.strip().lower().replace("_", "-").replace(" ", "-")
    normalized = re.sub(r"-+", "-", normalized)
    if not _NAME_PATTERN.fullmatch(normalized):
        raise ValueError(
            "Use 3-50 characters: lowercase letters, numbers and hyphens; "
            "start and end with a letter or number."
        )
    return normalized


def build_environment_plan(
    *,
    name: str,
    odoo_version: str,
    postgres_exposed: bool,
    workspace: Path | None = None,
    docker_reservations: tuple[DockerPortReservation, ...] | None = None,
) -> Environment:
    normalized_name = validate_environment_name(name)
    compatibility = get_compatibility(odoo_version)

    # Include running AND stopped Docker containers. Avoid reusing a planned
    # port within this same project, even if it is currently free on the host.
    docker_reservations = (
        get_docker_port_reservations() if docker_reservations is None else docker_reservations
    )
    reserved = {item.port for item in docker_reservations}

    http_port = find_free_port(8069, reserved_ports=reserved)
    reserved.add(http_port)
    longpolling_port = find_free_port(8071, reserved_ports=reserved)
    reserved.add(longpolling_port)
    gevent_port = find_free_port(8072, reserved_ports=reserved)
    reserved.add(gevent_port)
    postgres_port = (
        find_free_port(5432, reserved_ports=reserved) if postgres_exposed else None
    )
    root = (workspace or default_workspace()).expanduser().resolve()

    return Environment(
        name=normalized_name,
        path=root / normalized_name,
        odoo_version=compatibility.odoo_version,
        odoo_image=compatibility.image,
        postgres_version=compatibility.postgres_version,
        postgres_image=f"postgres:{compatibility.postgres_version}",
        http_port=http_port,
        longpolling_port=longpolling_port,
        gevent_port=gevent_port,
        postgres_exposed=postgres_exposed,
        postgres_port=postgres_port,
        image_mode=compatibility.mode,
    )
