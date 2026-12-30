from __future__ import annotations

import json
import subprocess
from pathlib import Path

from odooenv.core import docker


def completed(returncode: int = 0, stdout: str = "", stderr: str = ""):
    return subprocess.CompletedProcess(["docker"], returncode, stdout, stderr)


def test_validate_compose_success(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(docker, "_run", lambda *args, **kwargs: completed())
    result = docker.validate_compose(tmp_path)
    assert result.ok is True


def test_validate_compose_failure(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        docker,
        "_run",
        lambda *args, **kwargs: completed(returncode=1, stderr="invalid compose"),
    )
    result = docker.validate_compose(tmp_path)
    assert result.ok is False
    assert result.details == "invalid compose"


def test_inspect_container_reads_health(monkeypatch):
    payload = [{"State": {"Status": "running", "Running": True, "Health": {"Status": "healthy"}}}]
    monkeypatch.setattr(
        docker,
        "_run",
        lambda *args, **kwargs: completed(stdout=json.dumps(payload)),
    )
    state = docker.inspect_container("demo-db")
    assert state is not None
    assert state.running is True
    assert state.health == "healthy"


def test_wait_for_container_health_returns_when_healthy(monkeypatch):
    monkeypatch.setattr(
        docker,
        "inspect_container",
        lambda name: docker.ContainerState(name=name, status="running", running=True, health="healthy"),
    )
    result = docker.wait_for_container_health("demo-db", timeout=1, interval=0)
    assert result.ok is True
