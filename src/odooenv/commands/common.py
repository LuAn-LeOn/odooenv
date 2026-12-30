from __future__ import annotations

from pathlib import Path

from odooenv.core.registry import EnvironmentRegistry
from odooenv.models.environment import Environment


def load_registered_environment(name: str) -> Environment:
    registry = EnvironmentRegistry()
    entry = registry.get(name)
    if not entry:
        raise RuntimeError(f"Environment '{name}' is not registered.")
    environment = Environment.from_dict(entry)
    if not Path(environment.path).exists():
        raise RuntimeError(
            f"Environment '{name}' is registered, but its directory is missing: {environment.path}"
        )
    return environment
