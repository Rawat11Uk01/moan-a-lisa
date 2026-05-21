"""Validate and import user audio files."""

from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path
from typing import Optional, Tuple

from app.utils.paths import imports_dir
from app.utils.validators import (
    ALLOWED_AUDIO_EXT,
    MAX_IMPORT_BYTES,
    is_safe_import_path,
    validate_audio_extension,
)

logger = logging.getLogger("punishment_detector.importer")


def import_audio_file(source: Path) -> Tuple[Optional[Path], str]:
    """
    Copy validated audio into user imports folder.
    Returns (destination path, error message). error empty on success.
    """
    if not source.exists():
        return None, "File does not exist"
    if not validate_audio_extension(source):
        return None, f"Unsupported format. Allowed: {', '.join(ALLOWED_AUDIO_EXT)}"
    try:
        size = source.stat().st_size
    except OSError as exc:
        return None, str(exc)
    if size > MAX_IMPORT_BYTES:
        return None, "File exceeds 5 MB limit"
    if size < 100:
        return None, "File too small or empty"

    dest_dir = imports_dir()
    safe_name = f"{uuid.uuid4().hex}{source.suffix.lower()}"
    dest = dest_dir / safe_name
    try:
        shutil.copy2(source, dest)
    except OSError as exc:
        return None, f"Copy failed: {exc}"

    if not _validate_readable(dest):
        dest.unlink(missing_ok=True)
        return None, "Corrupted or unreadable audio file"

    return dest, ""


def _validate_readable(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext == ".wav":
        return _validate_wav(path)
    try:
        import pygame

        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.Sound(str(path))
        return True
    except Exception as exc:
        logger.debug("Audio validation failed: %s", exc)
        return False


def _validate_wav(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            header = f.read(12)
        return header[:4] == b"RIFF" and header[8:12] == b"WAVE"
    except OSError:
        return False


def list_imported_files() -> list[Path]:
    root = imports_dir()
    return sorted(
        p for p in root.iterdir()
        if p.is_file() and validate_audio_extension(p)
    )


def safe_import_path(path: Path) -> Optional[Path]:
    if is_safe_import_path(path, imports_dir()):
        return path
    return None
