from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from odooenv.core.platform import get_user_config_dir


class EnvironmentRegistry:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or get_user_config_dir()
        self.registry_file = self.base_dir / "environments.json"

    def ensure(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        if not self.registry_file.exists():
            self.registry_file.write_text("{}\n", encoding="utf-8")

    def load(self) -> dict[str, Any]:
        self.ensure()
        try:
            content = self.registry_file.read_text(encoding="utf-8")
            data = json.loads(content)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unable to read registry: {exc}") from exc

        if not isinstance(data, dict):
            raise RuntimeError("Registry has an invalid format.")
        return data

    def save(self, data: dict[str, Any]) -> None:
        self.ensure()
        temp_file = self.registry_file.with_suffix(".tmp")
        temp_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temp_file.replace(self.registry_file)

    def count(self) -> int:
        return len(self.load())

    def exists(self, name: str) -> bool:
        return name in self.load()

    def get(self, name: str) -> dict[str, Any] | None:
        value = self.load().get(name)
        return value if isinstance(value, dict) else None

    def register(self, name: str, data: dict[str, Any]) -> None:
        registry = self.load()
        if name in registry:
            raise RuntimeError(f"Environment '{name}' is already registered.")
        registry[name] = data
        self.save(registry)

    def remove(self, name: str) -> bool:
        registry = self.load()
        if name not in registry:
            return False
        del registry[name]
        self.save(registry)
        return True
