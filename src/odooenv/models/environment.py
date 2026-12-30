from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Environment:
    """Configuration selected for a local Odoo environment."""

    name: str
    path: Path
    odoo_version: str
    odoo_image: str
    postgres_version: str
    postgres_image: str
    http_port: int
    longpolling_port: int
    gevent_port: int
    postgres_exposed: bool
    postgres_port: int | None
    image_mode: str = "official"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["path"] = str(self.path)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Environment":
        payload = dict(data)
        payload["path"] = Path(payload["path"])
        return cls(**payload)
