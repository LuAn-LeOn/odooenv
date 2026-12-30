from pathlib import Path

import pytest

from odooenv.generators import create_environment_files
from odooenv.models.environment import Environment


def _environment(tmp_path: Path, *, postgres_exposed: bool = True) -> Environment:
    return Environment(
        name="test-environment",
        path=tmp_path / "test-environment",
        odoo_version="20.0",
        odoo_image="odoo:20.0",
        postgres_version="16",
        postgres_image="postgres:16",
        http_port=8069,
        longpolling_port=8071,
        gevent_port=8072,
        postgres_exposed=postgres_exposed,
        postgres_port=5432 if postgres_exposed else None,
    )


def test_create_environment_files(tmp_path: Path):
    env = _environment(tmp_path)
    generated = create_environment_files(env)

    assert (env.path / "compose.yml").exists()
    assert (env.path / ".env").exists()
    assert (env.path / "config" / "odoo.conf").exists()
    assert (env.path / "addons" / ".gitkeep").exists()
    assert (env.path / "addons" / "__init__.py").exists()

    compose = (env.path / "compose.yml").read_text(encoding="utf-8")
    env_file = (env.path / ".env").read_text(encoding="utf-8")
    config = (env.path / "config" / "odoo.conf").read_text(encoding="utf-8")

    assert '${ODOO_HTTP_PORT}:8069' in compose
    assert '${ODOO_LONGPOLLING_PORT}:8071' in compose
    assert '${ODOO_GEVENT_PORT}:8072' in compose
    assert '${POSTGRES_HOST_PORT}:5432' in compose
    assert "ODOO_HTTP_PORT=8069" in env_file
    assert "ODOO_LONGPOLLING_PORT=8071" in env_file
    assert "ODOO_GEVENT_PORT=8072" in env_file
    assert "POSTGRES_HOST_PORT=5432" in env_file
    assert generated.postgres_password in config
    assert generated.admin_password in config
    assert "http_interface = 0.0.0.0" in config
    assert "db_name = False" not in config


def test_postgres_port_is_omitted_when_not_exposed(tmp_path: Path):
    env = _environment(tmp_path, postgres_exposed=False)
    create_environment_files(env)

    compose = (env.path / "compose.yml").read_text(encoding="utf-8")
    env_file = (env.path / ".env").read_text(encoding="utf-8")

    assert "POSTGRES_HOST_PORT" not in env_file
    assert '${POSTGRES_HOST_PORT}:5432' not in compose


def test_refuses_non_empty_existing_directory(tmp_path: Path):
    env = _environment(tmp_path)
    env.path.mkdir(parents=True)
    (env.path / "existing.txt").write_text("do not overwrite", encoding="utf-8")

    with pytest.raises(RuntimeError):
        create_environment_files(env)
