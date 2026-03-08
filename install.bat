@echo off
chcp 65001 >nul
title AutoSub - Installer

echo.
echo ╔═══════════════════════════════════════════════════════════╗
echo ║              AutoSub - Dependency Installer               ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.

REM Check Python
echo [1/4] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: Python not found!
    echo.
    echo Download Python at: https://www.python.org/downloads/
    echo IMPORTANT: Check "Add Python to PATH" during installation!
    echo.
    pause
    exit /b 1
)
echo       Python found!

REM Check FFmpeg
echo.
echo [2/4] Checking FFmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo.
    echo WARNING: FFmpeg not found!
    echo.
    echo Install FFmpeg using one of these methods:
    echo   - winget install ffmpeg
    echo   - choco install ffmpeg
    echo   - Download: https://www.gyan.dev/ffmpeg/builds/
    echo.
    echo After installing, restart this installer.
    echo.
    pause
    exit /b 1
)
echo       FFmpeg found!

REM Create virtual environment if it doesn't exist
echo.
echo [3/4] Setting up virtual environment...
if not exist "%~dp0venv" (
    echo       Creating virtual environment...
    python -m venv "%~dp0venv"
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
)
echo       Virtual environment OK!

REM Install Python dependencies
echo.
echo [4/4] Installing Python libraries...
echo.
"%~dp0venv\Scripts\pip.exe" install -r "%~dp0requirements.txt"

if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo ═══════════════════════════════════════════════════════════
echo.
echo  INSTALLATION COMPLETE!
echo.
echo  Virtual environment created at: venv\
echo.
echo  How to use:
echo    1. Run the Pro GUI: AutoSub_Pro.bat
echo    2. Or drag a video onto: tiktok_captions.bat
echo    3. Or via terminal:
echo       venv\Scripts\python autosub_pro.py video.mp4
echo.
echo ═══════════════════════════════════════════════════════════
echo.
pause
