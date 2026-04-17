@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ========================================
echo       LanShare Launcher
echo       Local File Sharing
echo ========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python not found
    pause
    exit /b 1
)

set "DIR=%~dp0"
set "PORT=8000"

echo [1/2] Shared directory (empty = current)
set /p "USER_DIR=Path: "
if not "!USER_DIR!"=="" (
    if exist "!USER_DIR!" (
        set "DIR=!USER_DIR!"
    ) else (
        echo Directory not found, using current
    )
)

echo.
echo [2/2] Port (empty = 8000)
set /p "USER_PORT=Port: "
if not "!USER_PORT!"=="" (
    set "PORT=!USER_PORT!"
)

echo.
echo ---------------------------------------
echo   Directory: !DIR!
echo   Port: !PORT!
echo ---------------------------------------
echo.
echo Starting... (Ctrl+C to stop)
echo.

if "!DIR:~-1!"=="\" set "DIR=!DIR:~0,-1!"
python lanshare.py --dir "!DIR!" --port !PORT!

if errorlevel 1 (
    echo.
    echo Program exited with error
    pause
)
