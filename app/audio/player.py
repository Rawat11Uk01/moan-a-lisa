"""Pygame-based reaction audio playback with pitch shift."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger("punishment_detector.player")

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore


class AudioPlayer:
    """Non-blocking sound playback on a single channel."""

    def __init__(self, volume: float = 0.8) -> None:
        self._volume = volume
        self._initialized = False
        self._channel: Optional[object] = None

    def init(self) -> bool:
        if pygame is None:
            logger.error("pygame not available")
            return False
        if not self._initialized:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._channel = pygame.mixer.Channel(0)
            self._initialized = True
        return True

    def set_volume(self, percent: int) -> None:
        self._volume = max(0.0, min(1.0, percent / 100.0))

    def is_playing(self) -> bool:
        if not self._initialized or self._channel is None:
            return False
        return self._channel.get_busy()

    def play_file(
        self,
        path: Path,
        pitch_shift: bool = False,
        pitch_range: tuple[float, float] = (0.85, 1.15),
    ) -> bool:
        if pygame is None or not self._initialized:
            return False
        if self.is_playing():
            return False
        if not path.exists():
            logger.warning("Missing audio: %s", path)
            return False
        try:
            sound = pygame.mixer.Sound(str(path))
            if pitch_shift:
                sound = self._apply_pitch(sound, pitch_range)
            sound.set_volume(self._volume)
            self._channel.play(sound)
            return True
        except Exception as exc:
            logger.error("Playback failed %s: %s", path, exc)
            return False

    def stop(self) -> None:
        if self._channel:
            self._channel.stop()

    def quit(self) -> None:
        if pygame and self._initialized:
            pygame.mixer.quit()
            self._initialized = False

    def _apply_pitch(self, sound: object, pitch_range: tuple[float, float]) -> object:
        import random

        rate = random.uniform(*pitch_range)
        if abs(rate - 1.0) < 0.02:
            return sound
        try:
            arr = pygame.sndarray.array(sound)
            if arr.ndim == 1:
                arr = np.column_stack([arr, arr])
            n = arr.shape[0]
            new_n = max(1, int(n / rate))
            indices = np.linspace(0, n - 1, new_n).astype(int)
            resampled = arr[indices]
            return pygame.sndarray.make_sound(resampled)
        except Exception:
            return sound
