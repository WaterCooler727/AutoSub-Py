@echo off
chcp 65001 >nul
title Create Shortcut - AutoSub

echo.
echo Creating shortcut on Desktop...
echo.

set SCRIPT_PATH=%~dp0AutoSub_Pro.bat
set DESKTOP=%USERPROFILE%\Desktop
set SHORTCUT=%DESKTOP%\AutoSub Pro.lnk

REM Create shortcut using PowerShell
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = '%SCRIPT_PATH%'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'AutoSub Pro - Subtitle Generator'; $s.Save()"

if exist "%SHORTCUT%" (
    echo Shortcut created successfully on Desktop!
) else (
    echo Failed to create shortcut.
)

echo.
pause
