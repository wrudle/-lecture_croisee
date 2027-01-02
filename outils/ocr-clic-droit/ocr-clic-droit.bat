@echo off
setlocal DisableDelayedExpansion
title OCR - Lecture croisee

if /i "%~1"=="pdf" set "MODE=Pdf"
if /i "%~1"=="image" set "MODE=Image"

if not defined MODE (
    echo Mode inconnu.
    pause
    exit /b 2
)

if "%~2"=="" (
    echo Aucun fichier transmis.
    pause
    exit /b 2
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0ocr-clic-droit.ps1" -Mode "%MODE%" -InputPath "%~2"
set "CODE=%ERRORLEVEL%"

echo.
pause
exit /b %CODE%
