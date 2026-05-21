"""Synthetic audio generators for tests."""

from __future__ import annotations

import numpy as np

from app.config.defaults import BLOCK_SIZE, SAMPLE_RATE


def silence_blocks(count: int = 10) -> list[np.ndarray]:
    return [np.zeros(BLOCK_SIZE, dtype=np.float32) for _ in range(count)]


def impact_block(
    amplitude: float = 0.8,
    sample_rate: int = SAMPLE_RATE,
    block_size: int = BLOCK_SIZE,
) -> np.ndarray:
    """Sharp transient resembling a tap."""
    t = np.arange(block_size) / sample_rate
    env = np.exp(-t * 120)
    noise = np.random.randn(block_size).astype(np.float32) * 0.3
    tone = np.sin(2 * np.pi * 180 * t).astype(np.float32)
    block = (noise + tone) * env * amplitude
    return block.astype(np.float32)


def impact_sequence(
    gaps: int = 20,
    count: int = 1,
    amplitude: float = 0.85,
) -> list[np.ndarray]:
    blocks: list[np.ndarray] = []
    for _ in range(count):
        blocks.extend(silence_blocks(gaps))
        blocks.append(impact_block(amplitude))
    blocks.extend(silence_blocks(gaps))
    return blocks


def speech_like_blocks(count: int = 30) -> list[np.ndarray]:
    blocks = []
    for _ in range(count):
        t = np.arange(BLOCK_SIZE) / SAMPLE_RATE
        f0 = 180 + 20 * np.sin(2 * np.pi * 3 * t[0])
        wave = 0.15 * np.sin(2 * np.pi * f0 * t).astype(np.float32)
        wave += 0.05 * np.random.randn(BLOCK_SIZE).astype(np.float32)
        blocks.append(wave)
    return blocks


def fan_rumble_blocks(count: int = 40) -> list[np.ndarray]:
    blocks = []
    for _ in range(count):
        t = np.arange(BLOCK_SIZE) / SAMPLE_RATE
        wave = 0.08 * np.sin(2 * np.pi * 60 * t).astype(np.float32)
        wave += 0.02 * np.random.randn(BLOCK_SIZE).astype(np.float32)
        blocks.append(wave)
    return blocks


def typing_burst_blocks() -> list[np.ndarray]:
    blocks: list[np.ndarray] = silence_blocks(5)
    for _ in range(5):
        blocks.append(impact_block(0.35))
        blocks.extend(silence_blocks(2))
    blocks.extend(silence_blocks(10))
    return blocks
