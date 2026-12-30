from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PlatformInfo:
    system: str
    release: str
    machine: str
    display_name: str


def _linux_pretty_name() -> str | None:
    os_release = Path("/etc/os-release")
    if not os_release.exists():
        return None

    values: dict[str, str] = {}
    try:
        for line in os_release.read_text(encoding="utf-8").splitlines():
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key] = value.strip().strip('"')
    except OSError:
        return None

    return values.get("PRETTY_NAME")


def get_platform_info() -> PlatformInfo:
    system = platform.system()
    release = platform.release()
    machine = platform.machine()

    if system == "Linux":
        display_name = _linux_pretty_name() or f"Linux {release}"
    elif system == "Windows":
        display_name = f"Windows {platform.release()}"
    elif system == "Darwin":
        display_name = f"macOS {platform.mac_ver()[0] or release}"
    else:
        display_name = f"{system} {release}".strip()

    return PlatformInfo(
        system=system,
        release=release,
        machine=machine,
        display_name=display_name,
    )


def get_user_config_dir() -> Path:
    system = platform.system()
    if system == "Windows":
        base = Path(os.getenv("APPDATA", Path.home()))
        return base / "OdooEnv"

    return Path.home() / ".odooenv"
