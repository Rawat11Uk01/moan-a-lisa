"""Threaded detection pipeline bridging capture and UI."""

from __future__ import annotations

import logging
import queue
import threading
from typing import Callable, Optional

import numpy as np

from app.detection.impact_detector import DetectionResult, ImpactDetector

logger = logging.getLogger("punishment_detector.detection")


class DetectionProcessor(threading.Thread):
    """Consumes audio blocks from a queue and runs impact detection."""

    def __init__(
        self,
        audio_queue: queue.Queue,
        detector: ImpactDetector,
        on_trigger: Callable[[DetectionResult], None],
        on_level: Callable[[float, float], None],
        on_error: Callable[[str], None],
    ) -> None:
        super().__init__(daemon=True, name="DetectionProcessor")
        self._queue = audio_queue
        self._detector = detector
        self._on_trigger = on_trigger
        self._on_level = on_level
        self._on_error = on_error
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        while not self._stop.is_set():
            try:
                item = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue
            if item is None:
                break
            if isinstance(item, str):
                self._on_error(item)
                continue
            try:
                result = self._detector.process_block(item)
                self._on_level(result.rms, result.peak)
                if result.triggered:
                    logger.debug(
                        "Trigger rms=%.4f peak=%.4f score=%.2f",
                        result.rms,
                        result.peak,
                        result.transient_score,
                    )
                    self._on_trigger(result)
            except Exception as exc:
                logger.exception("Detection error: %s", exc)
                self._on_error(str(exc))
