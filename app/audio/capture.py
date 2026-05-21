"""Microphone capture via sounddevice in a background thread."""

from __future__ import annotations

import logging
import queue
import threading
from dataclasses import dataclass
from typing import Callable, List, Optional

import numpy as np

from app.config.defaults import BLOCK_SIZE, SAMPLE_RATE

logger = logging.getLogger("punishment_detector.capture")

try:
    import sounddevice as sd
except ImportError:
    sd = None  # type: ignore


@dataclass
class MicDevice:
    index: int
    name: str
    hostapi: str


def list_input_devices() -> List[MicDevice]:
    if sd is None:
        return []
    devices = []
    try:
        for i, dev in enumerate(sd.query_devices()):
            if dev["max_input_channels"] > 0:
                hostapi = sd.query_hostapis(dev["hostapi"])["name"]
                devices.append(MicDevice(i, dev["name"], hostapi))
    except Exception as exc:
        logger.error("Device query failed: %s", exc)
    return devices


class AudioCapture(threading.Thread):
    """Reads microphone blocks into a queue for the detection worker."""

    def __init__(
        self,
        out_queue: queue.Queue,
        device_index: Optional[int],
        on_error: Callable[[str], None],
        sample_rate: int = SAMPLE_RATE,
        block_size: int = BLOCK_SIZE,
    ) -> None:
        super().__init__(daemon=True, name="AudioCapture")
        self._queue = out_queue
        self._device = device_index
        self._on_error = on_error
        self.sample_rate = sample_rate
        self.block_size = block_size
        self._stop = threading.Event()
        self._stream: Optional[object] = None

    def stop(self) -> None:
        self._stop.set()
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def run(self) -> None:
        if sd is None:
            self._on_error("sounddevice is not installed")
            return
        devices = list_input_devices()
        if not devices:
            self._on_error("No microphone input devices found")
            return
        if self._device is None:
            try:
                self._device = sd.default.device[0]
            except Exception:
                self._device = devices[0].index

        while not self._stop.is_set():
            try:
                with sd.InputStream(
                    device=self._device,
                    channels=1,
                    samplerate=self.sample_rate,
                    blocksize=self.block_size,
                    dtype="float32",
                ) as stream:
                    self._stream = stream
                    logger.info("Mic stream opened on device %s", self._device)
                    while not self._stop.is_set():
                        data, overflowed = stream.read(self.block_size)
                        if overflowed:
                            logger.warning("Input overflow")
                        block = np.asarray(data, dtype=np.float32).flatten()
                        self._queue.put(block)
            except Exception as exc:
                msg = str(exc)
                logger.error("Capture error: %s", msg)
                self._on_error(msg)
                if self._stop.is_set():
                    break
                self._stop.wait(1.0)

        self._queue.put(None)
