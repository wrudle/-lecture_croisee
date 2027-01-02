@echo off
setlocal
title Installation OCR - Lecture croisee

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer-clic-droit.ps1"
set "CODE=%ERRORLEVEL%"

echo.
pause
exit /b %CODE%
