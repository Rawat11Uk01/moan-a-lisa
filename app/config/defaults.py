"""Default configuration values."""

from __future__ import annotations

CONFIG_VERSION = 1
SAMPLE_RATE = 48000
BLOCK_SIZE = 1024

CATEGORIES = ("funny", "anime", "robot", "dramatic", "sarcastic")

DEFAULT_CONFIG: dict = {
    "version": CONFIG_VERSION,
    "sensitivity": 50,
    "cooldown_ms": 400,
    "volume": 80,
    "mic_device": None,
    "audio_pack": "default",
    "categories_enabled": list(CATEGORIES),
    "animations_enabled": True,
    "always_on_top": False,
    "transparent_avatar": True,
    "avatar_visible": True,
    "pitch_shift_enabled": True,
    "keyboard_mode": False,
    "startup_with_windows": False,
    "minimize_to_tray": True,
    "debug_mode": False,
    "detection_running": False,
    "window_geometry": None,
    "avatar_geometry": None,
    "sound_weights": {},
    "rage_mode": True,
    "combo_mode": True,
    "idle_voice": True,
    "screen_shake": True,
    "comic_popups": True,
    "hit_flash": True,
}
