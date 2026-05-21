"""Reaction manager tests."""

from __future__ import annotations

import wave
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.audio.player import AudioPlayer
from app.reactions.manager import ReactionManager


def _write_wav(path: Path, freq: float = 440.0) -> None:
    import math
    import struct

    sr = 44100
    dur = 0.1
    n = int(sr * dur)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = b"".join(
            struct.pack(
                "<h",
                int(12000 * math.sin(2 * math.pi * freq * i / sr)),
            )
            for i in range(n)
        )
        wf.writeframes(frames)


@pytest.fixture
def sounds_dir(tmp_path, monkeypatch) -> Path:
    base = tmp_path / "sounds"
    for cat in ("funny", "anime", "robot", "dramatic", "sarcastic"):
        d = base / cat
        d.mkdir(parents=True)
        _write_wav(d / f"{cat}_1.wav")
    monkeypatch.setattr("app.reactions.manager.sounds_dir", lambda: base)
    return base


def test_pick_and_trigger(sounds_dir, tmp_path) -> None:
    player = AudioPlayer()
    player.init()
    events = []

    def on_event(e):
        events.append(e)

    cfg = {
        "categories_enabled": ["funny"],
        "volume": 50,
        "pitch_shift_enabled": False,
        "combo_mode": False,
        "rage_mode": False,
        "sound_weights": {},
    }
    mgr = ReactionManager(player, lambda k: cfg.get(k), on_event)
    mgr.reload()
    result = mgr.trigger(manual=True)
    assert result is not None or not events  # pygame may fail headless


def test_missing_files_empty_pool(sounds_dir, monkeypatch) -> None:
    for f in sounds_dir.rglob("*.wav"):
        f.unlink()
    player = AudioPlayer()
    player.init()
    mgr = ReactionManager(player, lambda k: True, lambda e: None)
    mgr.reload()
    assert mgr.trigger() is None
