from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OdooCompatibility:
    odoo_version: str
    postgres_version: str
    image: str
    mode: str
    supported: bool = True


# MVP catalog. Current official Odoo Docker repository publishes 18.0, 19.0 and 20.0.
# PostgreSQL versions are selected per Odoo major. Odoo 20 requires PostgreSQL 16+.
_COMPATIBILITY: dict[str, OdooCompatibility] = {
    "20.0": OdooCompatibility("20.0", "16", "odoo:20.0", "official"),
    "19.0": OdooCompatibility("19.0", "15", "odoo:19.0", "official"),
    "18.0": OdooCompatibility("18.0", "15", "odoo:18.0", "official"),
}


def supported_odoo_versions() -> list[str]:
    return list(_COMPATIBILITY.keys())


def get_compatibility(odoo_version: str) -> OdooCompatibility:
    try:
        return _COMPATIBILITY[odoo_version]
    except KeyError as exc:
        raise ValueError(f"Unsupported Odoo version in this OdooEnv release: {odoo_version}") from exc
