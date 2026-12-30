from __future__ import annotations

import json
import socket
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class DockerPortReservation:
    port: int
    container: str
    status: str
    container_port: str


def is_port_available(port: int, host: str = "0.0.0.0") -> bool:
    """Check a host port across IPv4 wildcard and IPv6 wildcard listeners.

    A successful check is a snapshot, not a guarantee; Docker may race the bind.
    """
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    addresses = [(socket.AF_INET, host)]
    if host == "0.0.0.0" and socket.has_ipv6:
        addresses.append((socket.AF_INET6, "::"))
    for family, address in addresses:
        try:
            with socket.socket(family, socket.SOCK_STREAM) as sock:
                if family == socket.AF_INET6:
                    sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                sock.bind((address, port))
        except OSError:
            return False
    return True


def find_free_port(
    start_port: int,
    host: str = "0.0.0.0",
    end_port: int = 65535,
    reserved_ports: set[int] | None = None,
) -> int:
    if start_port < 1 or end_port > 65535 or start_port > end_port:
        raise ValueError("Invalid port range.")
    reserved = reserved_ports or set()
    for port in range(start_port, end_port + 1):
        if port not in reserved and is_port_available(port, host=host):
            return port
    raise RuntimeError(f"No available host port found between {start_port} and {end_port}.")


def get_docker_port_reservations() -> tuple[DockerPortReservation, ...]:
    """Inspect published TCP host ports for ALL containers, running or stopped.

    Config.HostConfig.PortBindings is the authoritative configuration for
    stopped containers; docker ps Ports does not consistently show those bindings.
    Fail closed if Docker cannot be inspected, instead of risking conflicting
    port allocation. Do not modify existing containers.
    """
    try:
        listed = subprocess.run(
            ["docker", "ps", "-aq", "--no-trunc"],
            capture_output=True, text=True, timeout=20, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Unable to list Docker containers: {exc}") from exc
    if listed.returncode != 0:
        raise RuntimeError(
            "Unable to list Docker containers: "
            + (listed.stderr.strip() or listed.stdout.strip())
        )
    ids = [item.strip() for item in listed.stdout.splitlines() if item.strip()]
    if not ids:
        return ()
    reservations: list[DockerPortReservation] = []
    # Batch inspect avoids the command-line length limit on hosts with many containers.
    for index in range(0, len(ids), 50):
        try:
            inspected = subprocess.run(
                ["docker", "inspect", *ids[index:index + 50]],
                capture_output=True, text=True, timeout=30, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"Unable to inspect Docker containers: {exc}") from exc
        if inspected.returncode != 0:
            raise RuntimeError(
                "Unable to inspect Docker containers: "
                + (inspected.stderr.strip() or inspected.stdout.strip())
            )
        try:
            objects = json.loads(inspected.stdout)
        except (ValueError, TypeError) as exc:
            raise RuntimeError("Docker returned invalid container inspection data.") from exc
        if not isinstance(objects, list):
            raise RuntimeError("Unexpected Docker inspection format.")
        for obj in objects:
            if not isinstance(obj, dict):
                continue
            name = str(obj.get("Name", "unknown")).lstrip("/")
            status = str((obj.get("State") or {}).get("Status", "unknown"))
            bindings = (obj.get("HostConfig") or {}).get("PortBindings") or {}
            for container_port, published in bindings.items():
                if not container_port.endswith("/tcp") or not isinstance(published, list):
                    continue
                for binding in published:
                    if not isinstance(binding, dict):
                        continue
                    value = str(binding.get("HostPort", ""))
                    if value.isdigit() and 1 <= int(value) <= 65535:
                        reservations.append(DockerPortReservation(
                            port=int(value), container=name,
                            status=status, container_port=container_port,
                        ))
    return tuple(sorted(reservations, key=lambda item: (item.port, item.container)))
