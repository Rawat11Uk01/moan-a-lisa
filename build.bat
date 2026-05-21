@echo off
setlocal
cd /d "%~dp0"

if not exist .venv (
    python -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

powershell -ExecutionPolicy Bypass -File scripts\generate_assets.ps1
python scripts\generate_assets.py 2>nul

echo Running tests...
python -m pytest tests -q
if errorlevel 1 (
    echo Tests failed.
    exit /b 1
)

echo Building executable...
pyinstaller punishment_detector.spec --noconfirm

echo.
echo Build complete: dist\PunishmentDetector.exe
endlocal
