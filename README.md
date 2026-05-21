# Punishment Detector

A Windows desktop toy that listens for taps, knocks, and slaps on your laptop (via the built-in microphone) and responds with **safe-for-work** cartoon reactions—sound effects, comic popups, and an animated mascot.

> Comedic / reactive only. No explicit audio or content.

## Requirements

- Windows 10 or 11
- Python 3.12+
- Microphone (built-in or external)
- Microphone privacy permission enabled for the app

## Quick start

```powershell
cd me-moan
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts\generate_assets.ps1
python scripts\generate_assets.py
python run.py
```

Or from project root after install:

```powershell
python app\main.py
```

## Usage

1. Select your microphone and adjust **Sensitivity** / **Cooldown**.
2. Click **Start Detection** and tap the desk or laptop body.
3. Use **Test Trigger** to preview reactions without tapping.
4. Import custom `.wav` / `.mp3` / `.ogg` files (max 5 MB) via **Import Sound**.
5. Enable **Keyboard trigger mode** and press **F8** for manual triggers.
6. Minimize to tray to keep running in the background.

### Reaction categories

- funny, anime, robot, dramatic, sarcastic
- Combo mode (3 hits in 5 s)
- Rage mode (8 hits in 15 s)

Replace placeholder sounds in `app/assets/sounds/<category>/` or import your own SFW clips.

## Build executable

```powershell
build.bat
```

Output: `dist\PunishmentDetector.exe` (single-file).

Manual build:

```powershell
pip install -r requirements.txt
python scripts\generate_assets.py
pytest tests -q
pyinstaller punishment_detector.spec --noconfirm
```

## Project structure

```
app/
  main.py           Entry point
  gui/              PyQt6 UI + tray
  audio/            Capture, playback, import
  detection/        Impact algorithm + pipeline
  animation/        Vector mascot + effects
  reactions/        Category selection, combo/rage
  config/           JSON settings
  utils/            Paths, logging, Windows startup
  assets/           Sounds, icon, skins readme
tests/              Unit + stress tests
```

## Configuration

Settings are stored at:

`%APPDATA%\PunishmentDetector\config.json`

Imported audio:

`%APPDATA%\PunishmentDetector\imports\`

Logs:

`%APPDATA%\PunishmentDetector\logs\`

## Troubleshooting

| Issue | Suggestion |
|-------|------------|
| No triggers | Increase sensitivity; tap closer to mic; check Windows mic permissions |
| False triggers from speech | Lower sensitivity; increase cooldown |
| Fan noise triggers | Move laptop; lower sensitivity; fan filter is built-in |
| Feedback / echo | Lower speaker volume; use headphones |
| No microphone listed | Plug in a mic; restart app; check Sound settings |
| Pygame no sound | Ensure default playback device works; check volume slider |

## Architecture

- **AudioCapture** thread reads mic blocks via `sounddevice`
- **DetectionProcessor** thread runs `ImpactDetector` (RMS, transients, speech/fan/typing filters)
- Main Qt thread handles UI, `pygame` playback, and avatar animation
- JSON config persists between sessions

## License

Provided as-is for personal / educational use. Replace bundled placeholder tones with your own licensed SFX if redistributing.

## Manual QA checklist

- [ ] Tap desk / laptop → trigger within ~100 ms
- [ ] Continuous speech → few or no false triggers
- [ ] Rapid typing → suppressed
- [ ] Unplug mic → error shown; replug and restart
- [ ] Tray minimize → notification + reactions work
- [ ] 1+ hour run → stable CPU/RAM
- [ ] 125% DPI → crisp UI and avatar
