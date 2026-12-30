from pathlib import Path

from odooenv.core.registry import EnvironmentRegistry


def test_registry_is_created(tmp_path: Path) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")

    assert registry.load() == {}
    assert registry.registry_file.exists()


def test_registry_save_and_load(tmp_path: Path) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")
    expected = {"clinic-dev": {"odoo_version": "20.0", "odoo_port": 8069}}

    registry.save(expected)

    assert registry.load() == expected


def test_registry_remove_existing_entry(tmp_path: Path) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")
    registry.save({"test-environment": {"path": "/tmp/test-environment"}})

    assert registry.remove("test-environment") is True
    assert registry.load() == {}


def test_registry_remove_missing_entry(tmp_path: Path) -> None:
    registry = EnvironmentRegistry(tmp_path / "config")

    assert registry.remove("missing") is False
    assert registry.load() == {}
