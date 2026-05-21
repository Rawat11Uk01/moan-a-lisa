"""System tray icon and menu."""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon


class TrayController:
    """Manages tray icon, menu actions, and notifications."""

    def __init__(
        self,
        icon: QIcon,
        on_show: Callable[[], None],
        on_hide: Callable[[], None],
        on_toggle_detection: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._tray = QSystemTrayIcon(icon)
        self._on_toggle = on_toggle_detection
        menu = QMenu()
        show_act = QAction("Show", menu)
        show_act.triggered.connect(on_show)
        hide_act = QAction("Hide", menu)
        hide_act.triggered.connect(on_hide)
        self._toggle_act = QAction("Start Detection", menu)
        self._toggle_act.triggered.connect(self._toggle)
        quit_act = QAction("Quit", menu)
        quit_act.triggered.connect(on_quit)
        menu.addAction(show_act)
        menu.addAction(hide_act)
        menu.addSeparator()
        menu.addAction(self._toggle_act)
        menu.addSeparator()
        menu.addAction(quit_act)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_activated)
        self._detection_on = False
        self._show_window = on_show

    def _toggle(self) -> None:
        self._on_toggle()

    def set_show_handler(self, on_show: Callable[[], None]) -> None:
        self._show_window = on_show

    def _on_activated(self, reason) -> None:
        from PyQt6.QtWidgets import QSystemTrayIcon

        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()

    def show(self) -> None:
        self._tray.show()

    def set_detection_running(self, running: bool) -> None:
        self._detection_on = running
        self._toggle_act.setText("Stop Detection" if running else "Start Detection")

    def notify(self, title: str, message: str) -> None:
        self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 2000)
