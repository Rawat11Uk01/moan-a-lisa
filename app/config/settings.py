"""JSON configuration load/save with validation and migration."""

from __future__ import annotations

import json
import logging
import shutil
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config.defaults import CATEGORIES, CONFIG_VERSION, DEFAULT_CONFIG
from app.utils.paths import config_path
from app.utils.validators import clamp_float, clamp_int

logger = logging.getLogger("punishment_detector.config")


class ConfigManager:
    """Loads, validates, and persists user settings."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = deepcopy(DEFAULT_CONFIG)
        self._path = config_path()

    @property
    def data(self) -> dict[str, Any]:
        return self._data

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value

    def load(self) -> None:
        if not self._path.exists():
            logger.info("No config found; using defaults")
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            self._backup_corrupt()
            logger.error("Corrupt config: %s", exc)
            return
        self._data = self._validate_and_merge(raw)

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        try:
            tmp.write_text(
                json.dumps(self._data, indent=2), encoding="utf-8"
            )
            tmp.replace(self._path)
        except OSError as exc:
            logger.error("Failed to save config: %s", exc)

    def _backup_corrupt(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = self._path.with_suffix(f".corrupt.{stamp}.json")
        try:
            shutil.copy2(self._path, backup)
        except OSError:
            pass

    def _validate_and_merge(self, raw: dict[str, Any]) -> dict[str, Any]:
        merged = deepcopy(DEFAULT_CONFIG)
        version = raw.get("version", 0)
        if version < CONFIG_VERSION:
            raw = self._migrate(raw, version)
        elif version > CONFIG_VERSION:
            logger.warning("Config from newer version; merging cautiously")

        merged["version"] = CONFIG_VERSION
        merged["sensitivity"] = clamp_int(raw.get("sensitivity"), 50, 0, 100)
        merged["cooldown_ms"] = clamp_int(raw.get("cooldown_ms"), 400, 100, 3000)
        merged["volume"] = clamp_int(raw.get("volume"), 80, 0, 100)

        mic = raw.get("mic_device")
        merged["mic_device"] = mic if mic is None else int(mic)

        cats = raw.get("categories_enabled")
        if isinstance(cats, list):
            merged["categories_enabled"] = [
                c for c in cats if c in CATEGORIES
            ] or list(CATEGORIES)

        for key in (
            "animations_enabled",
            "always_on_top",
            "transparent_avatar",
            "avatar_visible",
            "pitch_shift_enabled",
            "keyboard_mode",
            "startup_with_windows",
            "minimize_to_tray",
            "debug_mode",
            "rage_mode",
            "combo_mode",
            "idle_voice",
            "screen_shake",
            "comic_popups",
            "hit_flash",
        ):
            if key in raw:
                merged[key] = bool(raw[key])

        if isinstance(raw.get("sound_weights"), dict):
            merged["sound_weights"] = {
                str(k): clamp_float(v, 1.0, 0.1, 10.0)
                for k, v in raw["sound_weights"].items()
            }

        for geo_key in ("window_geometry", "avatar_geometry"):
            g = raw.get(geo_key)
            if isinstance(g, (list, tuple)) and len(g) == 4:
                merged[geo_key] = [int(x) for x in g]

        if "audio_pack" in raw:
            merged["audio_pack"] = str(raw["audio_pack"])[:64]

        return merged

    def _migrate(self, raw: dict[str, Any], from_version: int) -> dict[str, Any]:
        logger.info("Migrating config from v%s to v%s", from_version, CONFIG_VERSION)
        raw["version"] = CONFIG_VERSION
        return raw
