"""Reusable GUI widgets."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)


class MicLevelMeter(QWidget):
    """Live microphone level display."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setTextVisible(True)
        self._bar.setFormat("Mic: %p%")
        self._label = QLabel("RMS: 0.000")
        layout.addWidget(self._bar)
        layout.addWidget(self._label)

    def set_level(self, rms: float, peak: float) -> None:
        level = min(100, int(rms * 800))
        self._bar.setValue(level)
        self._label.setText(f"RMS: {rms:.4f}  Peak: {peak:.4f}")


class EventLogWidget(QListWidget):
    """Scrollable trigger and system event log."""

    MAX_ITEMS = 200

    def append_event(self, message: str, debug: bool = False) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        prefix = "[DBG] " if debug else ""
        item = QListWidgetItem(f"{stamp} {prefix}{message}")
        self.insertItem(0, item)
        while self.count() > self.MAX_ITEMS:
            self.takeItem(self.count() - 1)
