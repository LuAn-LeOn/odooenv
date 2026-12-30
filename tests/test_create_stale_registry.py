from pathlib import Path

from odooenv.commands.create import _can_reuse_registered_name
from odooenv.core.docker import DockerResources
from odooenv.core.registry import EnvironmentRegistry


def test_stale_registry_is_removed_when_directory_and_docker_resources_are_missing(
    tmp_path: Path, monkeypatch
) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")
    missing_path = tmp_path / "workspace" / "test-environment"
    registry.save({"test-environment": {"path": str(missing_path)}})

    monkeypatch.setattr(
        "odooenv.commands.create.find_environment_resources",
        lambda _name: DockerResources(),
    )

    assert _can_reuse_registered_name(registry, "test-environment") is True
    assert registry.exists("test-environment") is False


def test_name_is_not_reused_when_registered_directory_still_exists(
    tmp_path: Path, monkeypatch
) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")
    existing_path = tmp_path / "workspace" / "test-environment"
    existing_path.mkdir(parents=True)
    registry.save({"test-environment": {"path": str(existing_path)}})

    called = False

    def fake_find(_name: str) -> DockerResources:
        nonlocal called
        called = True
        return DockerResources()

    monkeypatch.setattr("odooenv.commands.create.find_environment_resources", fake_find)

    assert _can_reuse_registered_name(registry, "test-environment") is False
    assert registry.exists("test-environment") is True
    assert called is False


def test_name_is_not_reused_when_docker_resources_remain(tmp_path: Path, monkeypatch) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")
    missing_path = tmp_path / "workspace" / "test-environment"
    registry.save({"test-environment": {"path": str(missing_path)}})

    monkeypatch.setattr(
        "odooenv.commands.create.find_environment_resources",
        lambda _name: DockerResources(containers=("test-environment-odoo",)),
    )

    assert _can_reuse_registered_name(registry, "test-environment") is False
    assert registry.exists("test-environment") is True


def test_name_is_not_reused_if_docker_cannot_be_verified(tmp_path: Path, monkeypatch) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")
    missing_path = tmp_path / "workspace" / "test-environment"
    registry.save({"test-environment": {"path": str(missing_path)}})

    def fail(_name: str) -> DockerResources:
        raise RuntimeError("Docker unavailable")

    monkeypatch.setattr("odooenv.commands.create.find_environment_resources", fail)

    assert _can_reuse_registered_name(registry, "test-environment") is False
    assert registry.exists("test-environment") is True
