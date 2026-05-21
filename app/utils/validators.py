"""Input validation helpers."""

from __future__ import annotations

from pathlib import Path

ALLOWED_AUDIO_EXT = {".wav", ".mp3", ".ogg"}
MAX_IMPORT_BYTES = 5 * 1024 * 1024


def clamp_int(value: object, default: int, lo: int, hi: int) -> int:
    try:
        v = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def clamp_float(value: object, default: float, lo: float, hi: float) -> float:
    try:
        v = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def is_safe_import_path(path: Path, imports_root: Path) -> bool:
    try:
        resolved = path.resolve()
        root = imports_root.resolve()
        return resolved.is_file() and root in resolved.parents
    except OSError:
        return False


def validate_audio_extension(path: Path) -> bool:
    return path.suffix.lower() in ALLOWED_AUDIO_EXT
