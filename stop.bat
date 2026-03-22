@echo off
title XHS Comment Analyzer - Stop

echo ============================================
echo    XHS Comment Analyzer - Stopping
echo ============================================
echo.

echo [INFO] Looking for running service (port 5001)...

REM Get PID from netstat
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr ":5001.*LISTENING"') do (
    set PID=%%a
)

if defined PID (
    echo [FOUND] Process PID: %PID%
    taskkill /F /PID %PID%
    if errorlevel 1 (
        echo [ERROR] Failed to stop, try manually:
        echo         taskkill /F /PID %PID%
    ) else (
        echo [OK] Service stopped successfully
    )
) else (
    echo [INFO] No running service found on port 5001
)

echo.
pause
