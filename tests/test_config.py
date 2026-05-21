"""Config manager tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.config.settings import ConfigManager


def test_defaults_when_missing(tmp_path, monkeypatch) -> None:
    cfg_file = tmp_path / "config.json"
    monkeypatch.setattr("app.config.settings.config_path", lambda: cfg_file)
    cm = ConfigManager()
    cm.load()
    assert cm.get("sensitivity") == 50
    assert cm.get("version") == 1


def test_corrupt_config_backup(tmp_path, monkeypatch) -> None:
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr("app.config.settings.config_path", lambda: cfg_file)
    cm = ConfigManager()
    cm.load()
    assert cm.get("cooldown_ms") == 400


def test_invalid_values_clamped(tmp_path, monkeypatch) -> None:
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text(
        json.dumps({"version": 1, "sensitivity": 999, "volume": -5, "cooldown_ms": 50}),
        encoding="utf-8",
    )
    monkeypatch.setattr("app.config.settings.config_path", lambda: cfg_file)
    cm = ConfigManager()
    cm.load()
    assert cm.get("sensitivity") == 100
    assert cm.get("volume") == 0
    assert cm.get("cooldown_ms") == 100


def test_save_roundtrip(tmp_path, monkeypatch) -> None:
    cfg_file = tmp_path / "config.json"
    monkeypatch.setattr("app.config.settings.config_path", lambda: cfg_file)
    cm = ConfigManager()
    cm.set("sensitivity", 77)
    cm.save()
    cm2 = ConfigManager()
    cm2.load()
    assert cm2.get("sensitivity") == 77
