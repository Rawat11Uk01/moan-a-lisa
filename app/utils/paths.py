"""Application path resolution for dev and frozen builds."""

from __future__ import annotations

import os
import sys
from pathlib import Path


APP_NAME = "PunishmentDetector"


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def app_root() -> Path:
    """Directory containing application code and bundled assets."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def user_data_dir() -> Path:
    """Writable per-user data directory."""
    base = os.environ.get("APPDATA")
    if not base:
        base = Path.home() / "AppData" / "Roaming"
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    return user_data_dir() / "config.json"


def imports_dir() -> Path:
    d = user_data_dir() / "imports"
    d.mkdir(parents=True, exist_ok=True)
    return d


def logs_dir() -> Path:
    d = user_data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def assets_dir() -> Path:
    return app_root() / "assets"


def sounds_dir() -> Path:
    return assets_dir() / "sounds"


def icon_path() -> Path:
    p = assets_dir() / "icon.ico"
    return p if p.exists() else assets_dir() / "icon.png"
