"""
Punishment Detector - entry point.

Listens for laptop taps/knocks via microphone and plays SFW cartoon reactions.
"""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from app.config.settings import ConfigManager
from app.gui.main_window import MainWindow
from app.utils.logging_setup import setup_logging
from app.utils.paths import icon_path


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Punishment Detector")
    app.setOrganizationName("PunishmentDetector")

    config = ConfigManager()
    config.load()

    import logging

    setup_logging(debug=bool(config.get("debug_mode")))
    logging.getLogger("punishment_detector").info("Starting Punishment Detector")

    ico = icon_path()
    if ico.exists():
        app.setWindowIcon(QIcon(str(ico)))

    window = MainWindow(config)
    window.show()

    code = app.exec()
    window.shutdown()
    return code


if __name__ == "__main__":
    sys.exit(main())
