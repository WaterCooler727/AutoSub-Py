@echo off
chcp 65001 >nul
title AutoSub Pro - Loading...

cd /d "%~dp0"

REM Run Pro GUI
"venv\Scripts\python.exe" "autosub_pro_gui.py"

if errorlevel 1 (
    echo.
    echo Error launching AutoSub Pro.
    pause
)
