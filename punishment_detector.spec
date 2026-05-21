# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Punishment Detector single-file build."""

import sys
from pathlib import Path

block_cipher = None
import os

root = Path(os.path.dirname(os.path.abspath(SPEC)))
app_dir = root / "app"

a = Analysis(
    [str(app_dir / "main.py")],
    pathex=[str(root)],
    binaries=[],
    datas=[
        (str(app_dir / "assets"), "app/assets"),
        (str(app_dir / "gui" / "styles.qss"), "app/gui"),
    ],
    hiddenimports=[
        "sounddevice",
        "numpy",
        "pygame",
        "pynput",
        "pynput.keyboard",
        "PyQt6",
        "PyQt6.QtCore",
        "PyQt6.QtGui",
        "PyQt6.QtWidgets",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="PunishmentDetector",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(app_dir / "assets" / "icon.ico") if (app_dir / "assets" / "icon.ico").exists() else None,
    version="win-version-info.txt" if (root / "win-version-info.txt").exists() else None,
)
