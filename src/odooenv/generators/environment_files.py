from __future__ import annotations

import secrets
from dataclasses import dataclass
from pathlib import Path

from odooenv.generators.render import render_template
from odooenv.models.environment import Environment


@dataclass(frozen=True)
class GeneratedEnvironment:
    environment: Environment
    postgres_user: str
    postgres_password: str
    admin_password: str


def _random_secret(length_bytes: int = 24) -> str:
    return secrets.token_urlsafe(length_bytes)


def create_environment_files(environment: Environment) -> GeneratedEnvironment:
    root = environment.path
    if root.exists():
        if any(root.iterdir()):
            raise RuntimeError(f"Target directory already exists and is not empty: {root}")
    else:
        root.mkdir(parents=True, exist_ok=False)

    addons_dir = root / "addons"
    config_dir = root / "config"
    addons_dir.mkdir(exist_ok=True)
    config_dir.mkdir(exist_ok=True)

    postgres_user = "odoo"
    postgres_password = _random_secret()
    admin_password = _random_secret()

    env_content = render_template(
        "env.j2",
        environment=environment,
        postgres_password=postgres_password,
        admin_password=admin_password,
    )
    compose_content = render_template(
        "compose.yml.j2",
        postgres_exposed=environment.postgres_exposed,
    )
    odoo_conf_content = render_template(
        "odoo.conf.j2",
        postgres_user=postgres_user,
        postgres_password=postgres_password,
        admin_password=admin_password,
    )

    env_file = root / ".env"
    compose_file = root / "compose.yml"
    odoo_conf_file = config_dir / "odoo.conf"

    env_file.write_text(env_content, encoding="utf-8")
    compose_file.write_text(compose_content, encoding="utf-8")
    odoo_conf_file.write_text(odoo_conf_content, encoding="utf-8")
    (addons_dir / "__init__.py").write_text("", encoding="utf-8")
    (addons_dir / ".gitkeep").write_text("", encoding="utf-8")
    (root / ".gitignore").write_text(
        ".env\nconfig/odoo.conf\n__pycache__/\n*.pyc\n",
        encoding="utf-8",
    )

    try:
        env_file.chmod(0o600)
    except OSError:
        # Best effort on platforms/filesystems that do not expose POSIX permissions.
        pass

    return GeneratedEnvironment(
        environment=environment,
        postgres_user=postgres_user,
        postgres_password=postgres_password,
        admin_password=admin_password,
    )
