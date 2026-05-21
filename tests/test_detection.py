"""Unit tests for impact detection."""

from __future__ import annotations

import time

import numpy as np
import pytest

from app.detection.impact_detector import ImpactDetector
from app.detection.simulator import (
    fan_rumble_blocks,
    impact_sequence,
    silence_blocks,
    speech_like_blocks,
    typing_burst_blocks,
)


@pytest.fixture
def detector() -> ImpactDetector:
    d = ImpactDetector(sensitivity=40, cooldown_ms=200)
    return d


def test_silence_no_trigger(detector: ImpactDetector) -> None:
    for block in silence_blocks(50):
        r = detector.process_block(block)
        assert not r.triggered


def test_impact_triggers(detector: ImpactDetector) -> None:
    triggered = False
    for block in impact_sequence(gaps=15, count=2):
        r = detector.process_block(block)
        if r.triggered:
            triggered = True
    assert triggered


def test_speech_mostly_suppressed() -> None:
    d = ImpactDetector(sensitivity=50, cooldown_ms=300)
    triggers = 0
    for block in speech_like_blocks(50):
        if d.process_block(block).triggered:
            triggers += 1
    assert triggers <= 1


def test_fan_suppressed() -> None:
    d = ImpactDetector(sensitivity=50, cooldown_ms=300)
    triggers = 0
    for block in fan_rumble_blocks(50):
        if d.process_block(block).triggered:
            triggers += 1
    assert triggers == 0


def test_typing_burst_suppressed() -> None:
    d = ImpactDetector(sensitivity=30, cooldown_ms=100)
    triggers = 0
    for block in typing_burst_blocks():
        if d.process_block(block).triggered:
            triggers += 1
    assert triggers <= 2


def test_cooldown_respected(detector: ImpactDetector) -> None:
    blocks = impact_sequence(gaps=1, count=5)
    triggers = []
    for block in blocks:
        r = detector.process_block(block)
        if r.triggered:
            triggers.append(time.monotonic())
    if len(triggers) >= 2:
        for i in range(1, len(triggers)):
            assert triggers[i] - triggers[i - 1] >= 0.15


def test_stress_10k_blocks(detector: ImpactDetector) -> None:
    blocks = silence_blocks(5000) + impact_sequence(5, 3) + silence_blocks(4997)
    for block in blocks:
        detector.process_block(block)
    assert detector.noise_floor > 0


def test_sensitivity_setters(detector: ImpactDetector) -> None:
    detector.set_sensitivity(0)
    detector.set_sensitivity(100)
    detector.set_cooldown_ms(500)
    detector.reset()
    assert detector.noise_floor >= 1e-6
