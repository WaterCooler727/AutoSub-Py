@echo off
chcp 65001 >nul
title AutoSub - TikTok Style Captions

echo.
echo ╔═══════════════════════════════════════════════════════════╗
echo ║          AutoSub - TikTok / Reels Style Captions         ║
echo ║                  (Word by Word)                          ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.

REM Check if a file was dragged onto this script
if "%~1"=="" (
    echo Usage: Drag a video file onto this .bat file
    echo.
    pause
    exit /b
)

REM Process the file with word-level timestamps
echo Processing: %~nx1
echo Mode: Word by word (TikTok style)
echo.

"%~dp0venv\Scripts\python.exe" "%~dp0subtitle_generator.py" "%~1" -w --format upper --max-words 3

echo.
echo Press any key to close...
pause >nul
