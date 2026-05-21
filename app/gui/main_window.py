"""Main application window."""

from __future__ import annotations

import logging
import queue
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QCloseEvent, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.animation.avatar_widget import AvatarWindow
from app.animation.effects import ComicPopup, ShakeController
from app.audio.capture import AudioCapture, list_input_devices
from app.audio.importer import import_audio_file
from app.audio.player import AudioPlayer
from app.config.defaults import CATEGORIES
from app.config.settings import ConfigManager
from app.detection.impact_detector import ImpactDetector
from app.detection.processor import DetectionProcessor
from app.gui.tray import TrayController
from app.gui.widgets import EventLogWidget, MicLevelMeter
from app.reactions.manager import ReactionEvent, ReactionManager
from app.utils import windows_startup
from app.utils.paths import icon_path

logger = logging.getLogger("punishment_detector.gui")


class MainWindow(QMainWindow):
    """Primary control panel for Punishment Detector."""

    trigger_ui = pyqtSignal(object)
    level_ui = pyqtSignal(float, float)
    error_ui = pyqtSignal(str)
    log_ui = pyqtSignal(str, bool)

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self._config = config
        self.setWindowTitle("Punishment Detector")
        self.resize(520, 720)

        self._audio_queue: queue.Queue = queue.Queue(maxsize=64)
        self._detector = ImpactDetector(
            sensitivity=config.get("sensitivity", 50),
            cooldown_ms=config.get("cooldown_ms", 400),
        )
        self._player = AudioPlayer(volume=config.get("volume", 80) / 100.0)
        self._player.init()

        self._capture: Optional[AudioCapture] = None
        self._processor: Optional[DetectionProcessor] = None
        self._detecting = False

        self._avatar = AvatarWindow()
        self._popup = ComicPopup()
        self._shake = ShakeController(self._avatar)

        self._reactions = ReactionManager(
            self._player,
            config.get,
            self._on_reaction_event,
        )

        self._build_ui()
        self._connect_signals()
        self._apply_config()
        self._setup_tray()
        self._setup_timers()
        self._setup_keyboard_hook()

        geo = config.get("window_geometry")
        if geo and len(geo) == 4:
            self.setGeometry(*geo)
        ageo = config.get("avatar_geometry")
        if ageo and len(ageo) == 4:
            self._avatar.setGeometry(*ageo)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        # Detection
        det_box = QGroupBox("Detection")
        det_lay = QHBoxLayout(det_box)
        self._start_btn = QPushButton("Start Detection")
        self._stop_btn = QPushButton("Stop")
        self._stop_btn.setObjectName("stopBtn")
        self._stop_btn.setEnabled(False)
        self._test_btn = QPushButton("Test Trigger")
        det_lay.addWidget(self._start_btn)
        det_lay.addWidget(self._stop_btn)
        det_lay.addWidget(self._test_btn)
        root.addWidget(det_box)

        # Input
        in_box = QGroupBox("Microphone")
        in_lay = QVBoxLayout(in_box)
        self._mic_combo = QComboBox()
        self._refresh_mics()
        in_lay.addWidget(QLabel("Input device:"))
        in_lay.addWidget(self._mic_combo)
        self._meter = MicLevelMeter()
        in_lay.addWidget(self._meter)
        root.addWidget(in_box)

        # Tuning
        tune_box = QGroupBox("Tuning")
        tune_lay = QVBoxLayout(tune_box)
        self._sens_slider = self._make_slider("Sensitivity", 0, 100, self._config.get("sensitivity", 50))
        self._cool_slider = self._make_slider("Cooldown (ms)", 100, 3000, self._config.get("cooldown_ms", 400))
        tune_lay.addLayout(self._sens_slider[0])
        tune_lay.addLayout(self._cool_slider[0])
        root.addWidget(tune_box)

        # Reactions
        react_box = QGroupBox("Reactions")
        react_lay = QVBoxLayout(react_box)
        self._pack_combo = QComboBox()
        self._pack_combo.addItems(["default", "custom"])
        react_lay.addWidget(QLabel("Audio pack:"))
        react_lay.addWidget(self._pack_combo)
        self._cat_checks = {}
        cats_row = QHBoxLayout()
        for cat in CATEGORIES:
            cb = QCheckBox(cat.capitalize())
            cb.setChecked(cat in self._config.get("categories_enabled", CATEGORIES))
            self._cat_checks[cat] = cb
            cats_row.addWidget(cb)
        react_lay.addLayout(cats_row)
        self._vol_slider = self._make_slider("Volume", 0, 100, self._config.get("volume", 80))
        react_lay.addLayout(self._vol_slider[0])
        imp_row = QHBoxLayout()
        self._import_btn = QPushButton("Import Sound...")
        imp_row.addWidget(self._import_btn)
        react_lay.addLayout(imp_row)
        root.addWidget(react_box)

        # Display
        disp_box = QGroupBox("Display")
        disp_lay = QVBoxLayout(disp_box)
        self._anim_cb = QCheckBox("Enable animations")
        self._anim_cb.setChecked(self._config.get("animations_enabled", True))
        self._top_cb = QCheckBox("Avatar always on top")
        self._top_cb.setChecked(self._config.get("always_on_top", False))
        self._trans_cb = QCheckBox("Transparent avatar")
        self._trans_cb.setChecked(self._config.get("transparent_avatar", True))
        self._shake_cb = QCheckBox("Screen shake")
        self._shake_cb.setChecked(self._config.get("screen_shake", True))
        self._popup_cb = QCheckBox("Comic popups")
        self._popup_cb.setChecked(self._config.get("comic_popups", True))
        self._flash_cb = QCheckBox("Hit flash")
        self._flash_cb.setChecked(self._config.get("hit_flash", True))
        for w in (self._anim_cb, self._top_cb, self._trans_cb, self._shake_cb, self._popup_cb, self._flash_cb):
            disp_lay.addWidget(w)
        root.addWidget(disp_box)

        # Extras
        ex_box = QGroupBox("Extras")
        ex_lay = QVBoxLayout(ex_box)
        self._rage_cb = QCheckBox("Rage mode (8 hits / 15s)")
        self._rage_cb.setChecked(self._config.get("rage_mode", True))
        self._combo_cb = QCheckBox("Combo reactions")
        self._combo_cb.setChecked(self._config.get("combo_mode", True))
        self._idle_cb = QCheckBox("Idle voice lines")
        self._idle_cb.setChecked(self._config.get("idle_voice", True))
        self._pitch_cb = QCheckBox("Random pitch shift")
        self._pitch_cb.setChecked(self._config.get("pitch_shift_enabled", True))
        self._kb_cb = QCheckBox("Keyboard trigger mode (F8)")
        self._kb_cb.setChecked(self._config.get("keyboard_mode", False))
        self._debug_cb = QCheckBox("Debug mode")
        self._debug_cb.setChecked(self._config.get("debug_mode", False))
        for w in (self._rage_cb, self._combo_cb, self._idle_cb, self._pitch_cb, self._kb_cb, self._debug_cb):
            ex_lay.addWidget(w)
        root.addWidget(ex_box)

        # System
        sys_box = QGroupBox("System")
        sys_lay = QVBoxLayout(sys_box)
        self._startup_cb = QCheckBox("Start with Windows")
        self._startup_cb.setChecked(windows_startup.is_startup_enabled())
        self._tray_cb = QCheckBox("Minimize to tray")
        self._tray_cb.setChecked(self._config.get("minimize_to_tray", True))
        sys_lay.addWidget(self._startup_cb)
        sys_lay.addWidget(self._tray_cb)
        root.addWidget(sys_box)

        # Log
        log_box = QGroupBox("Event Log")
        log_lay = QVBoxLayout(log_box)
        self._log = EventLogWidget()
        log_lay.addWidget(self._log)
        root.addWidget(log_box, stretch=1)

        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._status.showMessage("Ready")

        qss_path = Path(__file__).parent / "styles.qss"
        if qss_path.exists():
            self.setStyleSheet(qss_path.read_text(encoding="utf-8"))

    def _make_slider(self, label: str, lo: int, hi: int, value: int):
        row = QHBoxLayout()
        lbl = QLabel(f"{label}: {value}")
        slider = QSlider()
        slider.setOrientation(Qt.Orientation.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(value)
        slider.valueChanged.connect(lambda v, l=lbl, n=label: l.setText(f"{n}: {v}"))
        row.addWidget(lbl)
        row.addWidget(slider)
        return row, slider, lbl

    def _connect_signals(self) -> None:
        self._start_btn.clicked.connect(self.start_detection)
        self._stop_btn.clicked.connect(self.stop_detection)
        self._test_btn.clicked.connect(self.test_trigger)
        self._import_btn.clicked.connect(self._import_sound)
        self._sens_slider[1].valueChanged.connect(self._on_sensitivity)
        self._cool_slider[1].valueChanged.connect(self._on_cooldown)
        self._vol_slider[1].valueChanged.connect(self._on_volume)
        self.trigger_ui.connect(self._handle_trigger)
        self.level_ui.connect(self._meter.set_level)
        self.error_ui.connect(self._handle_error)
        self.log_ui.connect(self._append_log)
        self._startup_cb.toggled.connect(self._on_startup)
        self._kb_cb.toggled.connect(self._on_keyboard_mode)
        self._top_cb.toggled.connect(
            lambda v: self._avatar.set_always_on_top(v)
        )
        for cat, cb in self._cat_checks.items():
            cb.toggled.connect(self._save_categories)

    def _setup_tray(self) -> None:
        icon = QIcon(str(icon_path())) if icon_path().exists() else self.style().standardIcon(
            self.style().StandardPixmap.SP_ComputerIcon
        )
        self._tray = TrayController(
            icon,
            on_show=self.show,
            on_hide=self.hide,
            on_toggle_detection=self._tray_toggle,
            on_quit=lambda: QApplication.quit(),
        )
        self._tray.set_show_handler(self._show_from_tray)
        self._tray.show()

    def _setup_timers(self) -> None:
        self._idle_timer = QTimer(self)
        self._idle_timer.timeout.connect(self._idle_line)
        self._idle_timer.setInterval(120_000)

    def _setup_keyboard_hook(self) -> None:
        self._kb_listener = None
        if self._config.get("keyboard_mode"):
            self._enable_keyboard()

    def _enable_keyboard(self) -> None:
        try:
            from pynput import keyboard

            def on_press(key):
                try:
                    if key == keyboard.Key.f8:
                        self.test_trigger()
                except Exception:
                    pass

            self._kb_listener = keyboard.Listener(on_press=on_press)
            self._kb_listener.start()
        except Exception as exc:
            logger.warning("Keyboard mode unavailable: %s", exc)

    def _apply_config(self) -> None:
        if self._config.get("avatar_visible", True):
            self._avatar.show()
        self._avatar.set_always_on_top(self._config.get("always_on_top", False))
        pack = self._config.get("audio_pack", "default")
        idx = self._pack_combo.findText(pack)
        if idx >= 0:
            self._pack_combo.setCurrentIndex(idx)

    def _refresh_mics(self) -> None:
        self._mic_combo.clear()
        devices = list_input_devices()
        for d in devices:
            self._mic_combo.addItem(f"{d.name} ({d.hostapi})", d.index)
        saved = self._config.get("mic_device")
        if saved is not None:
            for i in range(self._mic_combo.count()):
                if self._mic_combo.itemData(i) == saved:
                    self._mic_combo.setCurrentIndex(i)
                    break

    @pyqtSlot()
    def start_detection(self) -> None:
        if self._detecting:
            return
        self._detector.reset()
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break

        device = self._mic_combo.currentData()
        self._config.set("mic_device", device)

        self._capture = AudioCapture(self._audio_queue, device, self._emit_error)
        self._processor = DetectionProcessor(
            self._audio_queue,
            self._detector,
            self._emit_trigger,
            self._emit_level,
            self._emit_error,
        )
        self._capture.start()
        self._processor.start()
        self._detecting = True
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._tray.set_detection_running(True)
        self._idle_timer.start()
        self._status.showMessage("Detection running")
        self._append_log("Detection started")

    @pyqtSlot()
    def stop_detection(self) -> None:
        if not self._detecting:
            return
        if self._capture:
            self._capture.stop()
        if self._processor:
            self._processor.stop()
        self._detecting = False
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._tray.set_detection_running(False)
        self._idle_timer.stop()
        self._status.showMessage("Detection stopped")
        self._append_log("Detection stopped")

    def _show_from_tray(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def _tray_toggle(self) -> None:
        if self._detecting:
            self.stop_detection()
        else:
            self.start_detection()

    @pyqtSlot()
    def test_trigger(self) -> None:
        if self._player.is_playing():
            self._detector.set_feedback_guard(300)
        self._reactions.trigger(manual=True)
        self._append_log("Manual test trigger")

    def _emit_trigger(self, result) -> None:
        self.trigger_ui.emit(result)

    def _emit_level(self, rms: float, peak: float) -> None:
        self.level_ui.emit(rms, peak)

    def _emit_error(self, msg: str) -> None:
        self.error_ui.emit(msg)

    @pyqtSlot(object)
    def _handle_trigger(self, result) -> None:
        if self._player.is_playing():
            self._detector.set_feedback_guard(400)
        event = self._reactions.trigger()
        debug = self._debug_cb.isChecked()
        msg = f"IMPACT rms={result.rms:.4f} peak={result.peak:.4f}"
        if debug:
            msg += f" reason={result.reason} score={result.transient_score:.2f}"
        self._append_log(msg, debug=debug)
        if self.isHidden() and self._tray:
            self._tray.notify("Punishment Detector", "Impact detected!")

    def _on_reaction_event(self, event: ReactionEvent) -> None:
        if self._anim_cb.isChecked():
            self._avatar.avatar().set_state(
                event.animation,
                hit_flash=self._flash_cb.isChecked(),
                shake=False,
            )
            if self._shake_cb.isChecked():
                self._shake.shake()
        if self._popup_cb.isChecked():
            pos = self._avatar.mapToGlobal(self._avatar.rect().center())
            self._popup.show_text(event.popup_text, pos)

    @pyqtSlot(str)
    def _handle_error(self, msg: str) -> None:
        self._append_log(f"ERROR: {msg}")
        self._status.showMessage(msg)
        if "permission" in msg.lower() or "device" in msg.lower():
            QMessageBox.warning(self, "Audio Error", msg)

    @pyqtSlot(str, bool)
    def _append_log(self, msg: str, debug: bool = False) -> None:
        if debug and not self._debug_cb.isChecked():
            return
        self._log.append_event(msg, debug=debug)

    def _on_sensitivity(self, v: int) -> None:
        self._detector.set_sensitivity(v)
        self._config.set("sensitivity", v)

    def _on_cooldown(self, v: int) -> None:
        self._detector.set_cooldown_ms(v)
        self._config.set("cooldown_ms", v)

    def _on_volume(self, v: int) -> None:
        self._player.set_volume(v)
        self._config.set("volume", v)

    def _save_categories(self) -> None:
        enabled = [c for c, cb in self._cat_checks.items() if cb.isChecked()]
        self._config.set("categories_enabled", enabled or list(CATEGORIES))

    def _on_keyboard_mode(self, checked: bool) -> None:
        self._config.set("keyboard_mode", checked)
        if checked:
            self._enable_keyboard()
        elif getattr(self, "_kb_listener", None):
            try:
                self._kb_listener.stop()
            except Exception:
                pass
            self._kb_listener = None

    def _on_startup(self, checked: bool) -> None:
        if not windows_startup.set_startup_enabled(checked):
            QMessageBox.warning(self, "Startup", "Could not update Windows startup setting.")
            self._startup_cb.blockSignals(True)
            self._startup_cb.setChecked(windows_startup.is_startup_enabled())
            self._startup_cb.blockSignals(False)
        self._config.set("startup_with_windows", checked)

    def _import_sound(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import reaction sound",
            "",
            "Audio (*.wav *.mp3 *.ogg)",
        )
        if not path:
            return
        dest, err = import_audio_file(Path(path))
        if err:
            QMessageBox.warning(self, "Import failed", err)
            self._append_log(f"Import failed: {err}")
        else:
            self._reactions.reload()
            self._append_log(f"Imported: {dest.name}")

    def _idle_line(self) -> None:
        if self._detecting:
            self._reactions.play_idle()

    def _persist(self) -> None:
        self._config.set("window_geometry", [
            self.x(), self.y(), self.width(), self.height()
        ])
        g = self._avatar.geometry()
        self._config.set("avatar_geometry", [g.x(), g.y(), g.width(), g.height()])
        self._config.set("animations_enabled", self._anim_cb.isChecked())
        self._config.set("always_on_top", self._top_cb.isChecked())
        self._config.set("transparent_avatar", self._trans_cb.isChecked())
        self._config.set("screen_shake", self._shake_cb.isChecked())
        self._config.set("comic_popups", self._popup_cb.isChecked())
        self._config.set("hit_flash", self._flash_cb.isChecked())
        self._config.set("rage_mode", self._rage_cb.isChecked())
        self._config.set("combo_mode", self._combo_cb.isChecked())
        self._config.set("idle_voice", self._idle_cb.isChecked())
        self._config.set("pitch_shift_enabled", self._pitch_cb.isChecked())
        self._config.set("keyboard_mode", self._kb_cb.isChecked())
        self._config.set("debug_mode", self._debug_cb.isChecked())
        self._config.set("minimize_to_tray", self._tray_cb.isChecked())
        self._config.set("audio_pack", self._pack_combo.currentText())
        self._config.save()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._tray_cb.isChecked() and self._tray:
            event.ignore()
            self.hide()
            self._tray.notify("Punishment Detector", "Running in system tray")
            return
        self.shutdown()
        event.accept()

    def shutdown(self) -> None:
        self.stop_detection()
        self._persist()
        self._player.quit()
        if getattr(self, "_kb_listener", None):
            try:
                self._kb_listener.stop()
            except Exception:
                pass
        self._avatar.close()
