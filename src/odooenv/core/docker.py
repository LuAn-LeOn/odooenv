from __future__ import annotations

import json
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    message: str
    details: str | None = None


@dataclass(frozen=True)
class DockerResources:
    containers: tuple[str, ...] = ()
    volumes: tuple[str, ...] = ()
    networks: tuple[str, ...] = ()

    @property
    def exists(self) -> bool:
        return bool(self.containers or self.volumes or self.networks)

    @property
    def names(self) -> tuple[str, ...]:
        return self.containers + self.volumes + self.networks


@dataclass(frozen=True)
class ContainerState:
    name: str
    status: str
    running: bool
    health: str | None = None


def _run(
    command: list[str],
    timeout: int = 8,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
        cwd=str(cwd) if cwd else None,
    )


def check_docker_installed() -> CheckResult:
    executable = shutil.which("docker")
    if not executable:
        return CheckResult(False, "Docker is not installed or is not in PATH.")

    try:
        result = _run(["docker", "--version"])
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker could not be executed.", str(exc))

    if result.returncode != 0:
        return CheckResult(False, "Docker could not be executed.", result.stderr.strip())

    return CheckResult(True, "Docker installed.", result.stdout.strip())


def check_docker_engine() -> CheckResult:
    try:
        result = _run(["docker", "info", "--format", "{{.ServerVersion}}"])
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker Engine is not responding.", str(exc))

    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        return CheckResult(False, "Docker Engine is not running or is inaccessible.", details)

    server_version = result.stdout.strip()
    return CheckResult(True, "Docker Engine running.", f"Server {server_version}")


def check_compose() -> CheckResult:
    try:
        result = _run(["docker", "compose", "version", "--short"])
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker Compose could not be executed.", str(exc))

    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        return CheckResult(False, "Docker Compose v2 is not available.", details)

    return CheckResult(True, "Docker Compose available.", result.stdout.strip())


def _compose_command(path: Path, *args: str) -> list[str]:
    return ["docker", "compose", "--project-directory", str(path), *args]


def validate_compose(path: Path) -> CheckResult:
    try:
        result = _run(_compose_command(path, "config", "--quiet"), timeout=20, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Compose configuration could not be validated.", str(exc))
    if result.returncode != 0:
        return CheckResult(
            False,
            "Compose configuration is invalid.",
            result.stderr.strip() or result.stdout.strip(),
        )
    return CheckResult(True, "Compose configuration valid.")


def pull_compose_images(path: Path, timeout: int = 900) -> CheckResult:
    try:
        result = _run(_compose_command(path, "pull"), timeout=timeout, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker images could not be pulled.", str(exc))
    if result.returncode != 0:
        return CheckResult(
            False,
            "Docker image pull failed.",
            result.stderr.strip() or result.stdout.strip(),
        )
    return CheckResult(True, "Docker images ready.", result.stdout.strip() or None)


def compose_up(path: Path, timeout: int = 180) -> CheckResult:
    try:
        result = _run(_compose_command(path, "up", "-d"), timeout=timeout, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker Compose could not start the environment.", str(exc))
    if result.returncode != 0:
        return CheckResult(
            False,
            "Docker Compose failed to start the environment.",
            result.stderr.strip() or result.stdout.strip(),
        )
    return CheckResult(True, "Docker services started.", result.stdout.strip() or None)


def compose_start(path: Path, timeout: int = 120) -> CheckResult:
    try:
        result = _run(_compose_command(path, "start"), timeout=timeout, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker Compose could not start the environment.", str(exc))
    if result.returncode != 0:
        return CheckResult(False, "Environment start failed.", result.stderr.strip() or result.stdout.strip())
    return CheckResult(True, "Environment started.", result.stdout.strip() or None)


def compose_stop(path: Path, timeout: int = 120) -> CheckResult:
    try:
        result = _run(_compose_command(path, "stop"), timeout=timeout, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker Compose could not stop the environment.", str(exc))
    if result.returncode != 0:
        return CheckResult(False, "Environment stop failed.", result.stderr.strip() or result.stdout.strip())
    return CheckResult(True, "Environment stopped.", result.stdout.strip() or None)


def compose_restart(path: Path, timeout: int = 180) -> CheckResult:
    try:
        result = _run(_compose_command(path, "restart"), timeout=timeout, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker Compose could not restart the environment.", str(exc))
    if result.returncode != 0:
        return CheckResult(False, "Environment restart failed.", result.stderr.strip() or result.stdout.strip())
    return CheckResult(True, "Environment restarted.", result.stdout.strip() or None)


def compose_logs(path: Path, service: str | None = None, tail: int = 100) -> CheckResult:
    args = ["logs", "--tail", str(tail), "--no-color"]
    if service:
        args.append(service)
    try:
        result = _run(_compose_command(path, *args), timeout=30, cwd=path)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(False, "Docker logs could not be read.", str(exc))
    if result.returncode != 0:
        return CheckResult(False, "Unable to read Docker logs.", result.stderr.strip() or result.stdout.strip())
    return CheckResult(True, "Logs retrieved.", result.stdout)


def inspect_container(name: str) -> ContainerState | None:
    try:
        result = _run(["docker", "inspect", name], timeout=12)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)[0]
        state = data.get("State", {})
    except (json.JSONDecodeError, IndexError, TypeError):
        return None
    health_data = state.get("Health") or {}
    return ContainerState(
        name=name,
        status=str(state.get("Status", "unknown")),
        running=bool(state.get("Running", False)),
        health=health_data.get("Status"),
    )


def wait_for_container_health(name: str, timeout: int = 120, interval: float = 2.0) -> CheckResult:
    deadline = time.monotonic() + timeout
    last_state: ContainerState | None = None
    while time.monotonic() < deadline:
        state = inspect_container(name)
        if state is not None:
            last_state = state
            if state.health == "healthy":
                return CheckResult(True, f"{name} is healthy.")
            if state.health == "unhealthy":
                return CheckResult(False, f"{name} became unhealthy.")
            if not state.running and state.status in {"exited", "dead"}:
                return CheckResult(False, f"{name} stopped unexpectedly.", state.status)
        time.sleep(interval)
    detail = None if last_state is None else f"status={last_state.status}, health={last_state.health}"
    return CheckResult(False, f"Timed out waiting for {name} health.", detail)


def wait_for_http(
    url: str,
    timeout: int = 180,
    interval: float = 2.0,
    container_name: str | None = None,
) -> CheckResult:
    deadline = time.monotonic() + timeout
    last_error: str | None = None
    while time.monotonic() < deadline:
        if container_name:
            state = inspect_container(container_name)
            if state is not None and not state.running and state.status in {"exited", "dead"}:
                return CheckResult(
                    False,
                    f"{container_name} stopped unexpectedly while waiting for HTTP.",
                    f"status={state.status}",
                )
        try:
            request = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(request, timeout=4) as response:
                if 100 <= response.status < 600:
                    return CheckResult(True, "Odoo HTTP endpoint is responding.", f"HTTP {response.status}")
        except urllib.error.HTTPError as exc:
            return CheckResult(True, "Odoo HTTP endpoint is responding.", f"HTTP {exc.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = str(exc)
        time.sleep(interval)
    return CheckResult(False, "Timed out waiting for Odoo HTTP endpoint.", last_error)


def _lines(result: subprocess.CompletedProcess[str]) -> tuple[str, ...]:
    if result.returncode != 0:
        return ()
    return tuple(line.strip() for line in result.stdout.splitlines() if line.strip())


def find_environment_resources(name: str) -> DockerResources:
    """Find Docker resources that belong to an OdooEnv compose project."""
    if not check_docker_engine().ok:
        raise RuntimeError("Docker Engine is unavailable; Docker resources cannot be verified.")

    try:
        containers_result = _run([
            "docker", "ps", "-a", "--filter", f"label=com.docker.compose.project={name}",
            "--format", "{{.Names}}",
        ])
        volumes_result = _run([
            "docker", "volume", "ls", "--filter", f"label=com.docker.compose.project={name}",
            "--format", "{{.Name}}",
        ])
        networks_result = _run([
            "docker", "network", "ls", "--filter", f"label=com.docker.compose.project={name}",
            "--format", "{{.Name}}",
        ])
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Unable to inspect Docker resources: {exc}") from exc

    containers = set(_lines(containers_result))
    volumes = set(_lines(volumes_result))
    networks = set(_lines(networks_result))

    for candidate in (f"{name}-odoo", f"{name}-db"):
        try:
            result = _run(["docker", "container", "inspect", candidate, "--format", "{{.Name}}"])
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0:
            containers.add(candidate)

    for candidate in (f"{name}-odoo-data", f"{name}-db-data"):
        try:
            result = _run(["docker", "volume", "inspect", candidate, "--format", "{{.Name}}"])
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0:
            volumes.add(candidate)

    candidate = f"{name}-network"
    try:
        result = _run(["docker", "network", "inspect", candidate, "--format", "{{.Name}}"])
    except (OSError, subprocess.TimeoutExpired):
        result = None
    if result is not None and result.returncode == 0:
        networks.add(candidate)

    return DockerResources(
        containers=tuple(sorted(containers)),
        volumes=tuple(sorted(volumes)),
        networks=tuple(sorted(networks)),
    )
