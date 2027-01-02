@echo off
setlocal
title Desinstallation OCR - Lecture croisee

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0desinstaller-clic-droit.ps1"
set "CODE=%ERRORLEVEL%"

echo.
pause
exit /b %CODE%
