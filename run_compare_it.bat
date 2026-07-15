@echo off
REM Double-click this (requires start_server.bat running elsewhere).
REM Type any prompt and see all 4 routing tiers decide it, side by side.
cd /d "%~dp0"

if not exist venv (
    echo No virtual environment found. Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat
python compare_it.py

echo.
pause
