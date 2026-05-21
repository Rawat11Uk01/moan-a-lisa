"""Visual hit effects: popup text, flash, shake."""

from __future__ import annotations

import random
from typing import Optional

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QWidget


class ComicPopup(QLabel):
    """Floating comic-style reaction text."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        font = QFont("Segoe UI", 16, QFont.Weight.Bold)
        self.setFont(font)
        self.setStyleSheet("color: #FFE066; background: transparent;")
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_text(self, text: str, global_pos: QPoint, duration_ms: int = 1200) -> None:
        self.setText(text)
        self.adjustSize()
        offset = QPoint(random.randint(-20, 20), random.randint(-40, -10))
        self.move(global_pos + offset)
        self.show()
        self.raise_()
        self._timer.start(duration_ms)


class HitFlashOverlay(QWidget):
    """Brief white/red flash on avatar."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._alpha = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._fade)

    def flash(self) -> None:
        self._alpha = 180
        self.show()
        self.update()
        self._timer.start(40)

    def _fade(self) -> None:
        self._alpha = max(0, self._alpha - 30)
        self.update()
        if self._alpha <= 0:
            self._timer.stop()
            self.hide()

    def paintEvent(self, event) -> None:
        if self._alpha <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(255, 80, 80, self._alpha)
        p.fillRect(self.rect(), c)
        p.end()


class ShakeController:
    """Applies small position jitter to a window."""

    def __init__(self, widget: QWidget) -> None:
        self._widget = widget
        self._origin: Optional[QPoint] = None
        self._step = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)

    def shake(self, duration_ms: int = 200) -> None:
        if self._origin is None:
            self._origin = self._widget.pos()
        self._step = 0
        self._timer.start(30)
        QTimer.singleShot(duration_ms, self._timer.stop)
        QTimer.singleShot(duration_ms + 50, self._restore)

    def _tick(self) -> None:
        if self._origin is None:
            return
        import random

        dx = random.randint(-3, 3)
        dy = random.randint(-3, 3)
        self._widget.move(self._origin + QPoint(dx, dy))
        self._step += 1

    def _restore(self) -> None:
        if self._origin is not None:
            self._widget.move(self._origin)
