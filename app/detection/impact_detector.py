"""Microphone impact detection via RMS, transients, and false-positive filters."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

import numpy as np

from app.config.defaults import SAMPLE_RATE


@dataclass
class DetectionResult:
    triggered: bool
    rms: float
    peak: float
    reason: str = ""
    transient_score: float = 0.0


class ImpactDetector:
    """
    Detects sharp transient impacts (taps, knocks) using rolling energy
    and adaptive noise-floor thresholding.
    """

    def __init__(
        self,
        sample_rate: int = SAMPLE_RATE,
        sensitivity: int = 50,
        cooldown_ms: int = 400,
    ) -> None:
        self.sample_rate = sample_rate
        self._sensitivity = sensitivity
        self._cooldown_ms = cooldown_ms

        self._short_win = max(1, int(sample_rate * 0.025))
        self._long_win = max(self._short_win + 1, int(sample_rate * 0.2))

        self._noise_floor = 0.001
        self._noise_alpha = 0.02
        self._rms_short = 0.0
        self._rms_long = 0.0
        self._last_trigger_time = 0.0
        self._last_peak_time = 0.0
        self._speech_accum = 0.0
        self._fan_accum = 0.0
        self._typing_suppress_until = 0.0
        self._recent_peaks: list[tuple[float, float]] = []
        self._feedback_boost_until = 0.0
        self._block_duration = 0.0

        self._buf = np.zeros(self._long_win, dtype=np.float32)

    def set_sensitivity(self, value: int) -> None:
        self._sensitivity = max(0, min(100, value))

    def set_cooldown_ms(self, ms: int) -> None:
        self._cooldown_ms = max(100, min(3000, ms))

    def reset(self) -> None:
        self._noise_floor = 0.001
        self._rms_short = 0.0
        self._rms_long = 0.0
        self._speech_accum = 0.0
        self._fan_accum = 0.0
        self._recent_peaks.clear()
        self._buf.fill(0.0)

    def set_feedback_guard(self, duration_ms: int = 300) -> None:
        self._feedback_boost_until = time.monotonic() + duration_ms / 1000.0

    @property
    def noise_floor(self) -> float:
        return self._noise_floor

    @property
    def current_rms(self) -> float:
        return self._rms_short

    def _dynamic_threshold(self) -> float:
        sens = self._sensitivity / 100.0
        mult = 2.5 + sens * 3.0
        thr = self._noise_floor * mult + 0.0005
        if time.monotonic() < self._feedback_boost_until:
            thr *= 2.5
        return thr

    def process_block(self, samples: np.ndarray) -> DetectionResult:
        if samples.size == 0:
            return DetectionResult(False, 0.0, 0.0)

        block = samples.astype(np.float32, copy=False)
        if block.ndim > 1:
            block = block.mean(axis=1)

        n = block.size
        self._block_duration = n / self.sample_rate
        now = time.monotonic()

        peak = float(np.max(np.abs(block)))
        rms = float(np.sqrt(np.mean(block * block)))

        # Rolling buffers
        self._buf = np.roll(self._buf, -n)
        self._buf[-n:] = block
        rms_short = float(np.sqrt(np.mean(self._buf[-self._short_win :] ** 2)))
        rms_long = float(np.sqrt(np.mean(self._buf**2)))
        self._rms_short = rms_short
        self._rms_long = rms_long

        crest = peak / (rms + 1e-9)

        # Update noise floor during quiet periods
        if rms_short < self._dynamic_threshold() * 0.6:
            self._noise_floor = (
                1 - self._noise_alpha
            ) * self._noise_floor + self._noise_alpha * rms_short
            self._noise_floor = max(self._noise_floor, 1e-6)

        transient_score = (rms_short - rms_long) / (self._noise_floor + 1e-9)
        threshold = self._dynamic_threshold()

        # Cooldown
        if (now - self._last_trigger_time) * 1000 < self._cooldown_ms:
            return DetectionResult(
                False, rms_short, peak, "cooldown", transient_score
            )

        # Typing suppression window
        if now < self._typing_suppress_until:
            return DetectionResult(
                False, rms_short, peak, "typing_suppressed", transient_score
            )

        # Track peaks for typing pattern
        if peak > threshold * 0.8:
            self._recent_peaks.append((now, peak))
            self._recent_peaks = [
                (t, p) for t, p in self._recent_peaks if now - t < 0.5
            ]
            if self._detect_typing_burst(now):
                self._typing_suppress_until = now + 0.5

        # Debounce secondary peaks
        if (now - self._last_peak_time) < 0.08 and peak > threshold * 0.5:
            return DetectionResult(
                False, rms_short, peak, "debounce", transient_score
            )

        # Speech filter: sustained mid-band energy, moderate crest
        zcr = self._zero_crossing_rate(block)
        speech_band = self._band_energy_ratio(block, 300, 3400)
        if speech_band > 0.45 and crest < 4.0 and rms_long > threshold:
            self._speech_accum += self._block_duration
        else:
            self._speech_accum = max(0.0, self._speech_accum - self._block_duration * 2)

        if self._speech_accum > 0.3 and crest < 6.0:
            return DetectionResult(
                False, rms_short, peak, "speech", transient_score
            )

        # Fan filter: low crest sustained rumble
        if crest < 2.0 and rms_long > self._noise_floor * 3:
            self._fan_accum += self._block_duration
        else:
            self._fan_accum = max(0.0, self._fan_accum - self._block_duration)

        if self._fan_accum > 0.8:
            return DetectionResult(
                False, rms_short, peak, "fan", transient_score
            )

        # Impact: high transient + sufficient crest
        is_impact = (
            transient_score > 3.0 + (1.0 - self._sensitivity / 100.0) * 2.0
            and rms_short > threshold
            and crest > 3.5
            and peak > threshold * 1.2
        )

        if is_impact:
            self._last_trigger_time = now
            self._last_peak_time = now
            return DetectionResult(
                True, rms_short, peak, "impact", transient_score
            )

        if peak > threshold:
            self._last_peak_time = now

        return DetectionResult(
            False, rms_short, peak, "below_threshold", transient_score
        )

    def _detect_typing_burst(self, now: float) -> bool:
        recent = [(t, p) for t, p in self._recent_peaks if now - t < 0.35]
        if len(recent) < 3:
            return False
        times = [t for t, _ in recent]
        intervals = [times[i + 1] - times[i] for i in range(len(times) - 1)]
        if not intervals:
            return False
        avg = sum(intervals) / len(intervals)
        if avg < 0.02 or avg > 0.12:
            return False
        amps = [p for _, p in recent]
        spread = max(amps) - min(amps)
        return spread < max(amps) * 0.5

    @staticmethod
    def _zero_crossing_rate(block: np.ndarray) -> float:
        signs = np.signbit(block)
        return float(np.mean(signs[1:] != signs[:-1]))

    def _band_energy_ratio(
        self, block: np.ndarray, low_hz: float, high_hz: float
    ) -> float:
        n = block.size
        if n < 8:
            return 0.0
        spectrum = np.abs(np.fft.rfft(block))
        freqs = np.fft.rfftfreq(n, 1.0 / self.sample_rate)
        total = float(np.sum(spectrum**2)) + 1e-12
        mask = (freqs >= low_hz) & (freqs <= high_hz)
        band = float(np.sum(spectrum[mask] ** 2))
        return band / total
