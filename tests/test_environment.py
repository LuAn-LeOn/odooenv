from pathlib import Path

import pytest

from odooenv.core.environment import build_environment_plan, validate_environment_name


def test_validate_environment_name_normalizes_spaces_and_underscores():
    assert validate_environment_name("Clinic Dev_20") == "clinic-dev-20"


def test_validate_environment_name_rejects_invalid_name():
    with pytest.raises(ValueError):
        validate_environment_name("!!")


def test_build_environment_plan(monkeypatch, tmp_path: Path):
    ports = iter([8069, 8071, 8072, 5432])
    monkeypatch.setattr("odooenv.core.environment.find_free_port", lambda start, **kwargs: next(ports))

    env = build_environment_plan(
        name="clinic-dev",
        odoo_version="20.0",
        postgres_exposed=True,
        workspace=tmp_path,
        docker_reservations=(),
    )

    assert env.path == tmp_path.resolve() / "clinic-dev"
    assert env.http_port == 8069
    assert env.longpolling_port == 8071
    assert env.gevent_port == 8072
    assert env.postgres_port == 5432
    assert env.postgres_version == "16"
    assert env.odoo_image == "odoo:20.0"
    assert env.postgres_image == "postgres:16"
