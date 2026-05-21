"""Vector mascot avatar with animated reaction states."""

from __future__ import annotations

import math
from typing import Optional

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QWidget

from app.animation.effects import HitFlashOverlay, ShakeController


class AvatarWidget(QWidget):
    """Draws a simple round mascot with expression overlays."""

    STATES = ("idle", "shocked", "angry", "dizzy", "crying", "glitch")
    FRAME_COUNT = 10

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedSize(160, 180)
        self._state = "idle"
        self._frame = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance_frame)
        self._timer.start(33)
        self._flash = HitFlashOverlay(self)
        self._flash.setGeometry(self.rect())
        self._shake: Optional[ShakeController] = None

    def set_shake_controller(self, controller: ShakeController) -> None:
        self._shake = controller

    def set_state(self, state: str, hit_flash: bool = False, shake: bool = False) -> None:
        if state not in self.STATES:
            state = "shocked"
        self._state = state
        self._frame = 0
        if hit_flash:
            self._flash.setGeometry(self.rect())
            self._flash.flash()
        if shake and self._shake:
            self._shake.shake()
        self.update()

    def _advance_frame(self) -> None:
        self._frame = (self._frame + 1) % self.FRAME_COUNT
        if self._state == "idle":
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2 + 10
        t = self._frame / self.FRAME_COUNT

        # Body
        body_color = QColor(255, 200, 120)
        if self._state == "glitch" and self._frame % 2 == 0:
            body_color = QColor(120, 255, 200)
        p.setBrush(body_color)
        p.setPen(QPen(QColor(40, 30, 20), 3))
        bounce = math.sin(t * math.pi * 2) * 3 if self._state == "idle" else 0
        p.drawEllipse(cx - 50, cy - 55 + int(bounce), 100, 95)

        # Face
        self._draw_eyes(p, cx, cy, t)
        self._draw_mouth(p, cx, cy, t)

        # Dizzy stars
        if self._state == "dizzy":
            p.setPen(QPen(QColor(255, 220, 50), 2))
            for i in range(3):
                angle = t * 6.28 + i * 2.1
                sx = cx + int(55 * math.cos(angle))
                sy = cy - 70 + int(15 * math.sin(angle))
                p.drawLine(sx - 4, sy, sx + 4, sy)
                p.drawLine(sx, sy - 4, sx, sy + 4)

        # Glitch lines
        if self._state == "glitch":
            p.setPen(QPen(QColor(0, 255, 200), 2))
            for i in range(4):
                y = cy - 30 + i * 18 + (self._frame % 3) * 2
                p.drawLine(20, y, w - 20, y)

        p.end()

    def _draw_eyes(self, p: QPainter, cx: int, cy: int, t: float) -> None:
        p.setBrush(QColor(30, 30, 40))
        p.setPen(Qt.PenStyle.NoPen)
        if self._state == "shocked":
            p.drawEllipse(cx - 28, cy - 25, 18, 22)
            p.drawEllipse(cx + 10, cy - 25, 18, 22)
        elif self._state == "angry":
            p.drawEllipse(cx - 26, cy - 18, 14, 10)
            p.drawEllipse(cx + 12, cy - 18, 14, 10)
            p.setPen(QPen(QColor(40, 30, 20), 2))
            p.drawLine(cx - 35, cy - 32, cx - 12, cy - 22)
            p.drawLine(cx + 35, cy - 32, cx + 12, cy - 22)
        elif self._state == "crying":
            p.drawEllipse(cx - 24, cy - 20, 12, 14)
            p.drawEllipse(cx + 12, cy - 20, 12, 14)
            p.setBrush(QColor(100, 180, 255, 180))
            p.drawEllipse(cx - 30, cy, 8, 14)
            p.drawEllipse(cx + 22, cy, 8, 14)
        elif self._state == "glitch":
            offset = 4 if self._frame % 2 else -4
            p.drawRect(cx - 28 + offset, cy - 20, 16, 12)
            p.drawRect(cx + 12 - offset, cy - 20, 16, 12)
        elif self._state == "dizzy":
            p.drawEllipse(cx - 22, cy - 18, 10, 10)
            p.drawEllipse(cx + 12, cy - 18, 10, 10)
        else:
            p.drawEllipse(cx - 24, cy - 18, 12, 14)
            p.drawEllipse(cx + 12, cy - 18, 12, 14)

    def _draw_mouth(self, p: QPainter, cx: int, cy: int, t: float) -> None:
        p.setPen(QPen(QColor(40, 30, 20), 3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self._state in ("shocked", "dizzy"):
            p.drawEllipse(cx - 15, cy + 5, 30, 25)
        elif self._state == "angry":
            p.drawLine(cx - 18, cy + 25, cx + 18, cy + 25)
        elif self._state == "crying":
            p.drawArc(cx - 18, cy + 15, 36, 20, 0, -180 * 16)
        elif self._state == "glitch":
            p.drawLine(cx - 20, cy + 20, cx + 20, cy + 12)
        else:
            smile = int(5 * math.sin(t * math.pi * 2))
            p.drawArc(cx - 18, cy + 8 + smile, 36, 18, 200 * 16, 140 * 16)


class AvatarWindow(QWidget):
    """Frameless floating avatar window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Punishment Detector Avatar")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._avatar = AvatarWidget(self)
        self._avatar.move(0, 0)
        self._shake = ShakeController(self)
        self._avatar.set_shake_controller(self._shake)
        self.resize(160, 180)
        self._drag_pos: Optional[QPoint] = None

    def avatar(self) -> AvatarWidget:
        return self._avatar

    def set_always_on_top(self, on: bool) -> None:
        flags = self.windowFlags()
        if on:
            self.setWindowFlags(flags | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(flags & ~Qt.WindowType.WindowStaysOnTopHint)
        self.show()

    def set_click_through(self, enabled: bool) -> None:
        if enabled:
            self.setWindowFlags(
                self.windowFlags() | Qt.WindowType.WindowTransparentForInput
            )
        else:
            self.setWindowFlags(
                self.windowFlags() & ~Qt.WindowType.WindowTransparentForInput
            )
        self.show()

    def clamp_to_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        pos = self.pos()
        x = max(geo.left(), min(pos.x(), geo.right() - self.width()))
        y = max(geo.top(), min(pos.y(), geo.bottom() - self.height()))
        self.move(x, y)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        self.clamp_to_screen()
