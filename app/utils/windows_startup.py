"""Windows startup registry toggle."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

logger = logging.getLogger("punishment_detector.startup")

REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_VALUE_NAME = "PunishmentDetector"


def _executable_path() -> str:
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    main = Path(__file__).resolve().parent.parent / "main.py"
    python = Path(sys.executable).resolve()
    return f'"{python}" "{main.resolve()}"'


def is_startup_enabled() -> bool:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY) as key:
            winreg.QueryValueEx(key, APP_VALUE_NAME)
            return True
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> bool:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(
                    key, APP_VALUE_NAME, 0, winreg.REG_SZ, _executable_path()
                )
                logger.info("Startup enabled")
            else:
                try:
                    winreg.DeleteValue(key, APP_VALUE_NAME)
                except OSError:
                    pass
                logger.info("Startup disabled")
        return True
    except OSError as exc:
        logger.error("Failed to set startup: %s", exc)
        return False
