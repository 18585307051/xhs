@echo off
setlocal enabledelayedexpansion
title XHS Comment Analyzer

echo ============================================
echo    XHS Comment Analyzer - Starting
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.8+
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

REM Check virtual environment
if not exist "venv\Scripts\activate.bat" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check dependencies
pip show flask >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed

    REM Install Playwright browser
    echo [INFO] Installing Playwright browser...
    playwright install chromium
    if errorlevel 1 (
        echo [WARN] Playwright install failed, run manually: playwright install chromium
    )
)

REM Create directories
if not exist "data" mkdir data
if not exist "output" mkdir output
if not exist "logs" mkdir logs
if not exist "fonts" mkdir fonts

echo.
echo [START] Starting server...
echo [URL]   http://localhost:5001
echo [TIP]   Press Ctrl+C to stop
echo ============================================
echo.

python app.py

pause
