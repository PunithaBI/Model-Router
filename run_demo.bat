@echo off
REM Double-click this (requires start_server.bat running elsewhere).
cd /d "%~dp0"

if not exist venv (
    echo No virtual environment found. Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat
python demo.py

echo.
pause
