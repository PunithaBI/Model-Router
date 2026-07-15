@echo off
REM Double-click this (requires start_server.bat running elsewhere).
REM Lets you type your own task_type and prompt and see the full breakdown.
cd /d "%~dp0"

if not exist venv (
    echo No virtual environment found. Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat
python try_it.py

echo.
pause
