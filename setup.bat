@echo off
REM Run this ONCE (or again after requirements.txt changes).
cd /d "%~dp0"

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
) else (
    echo Virtual environment already exists, skipping creation.
)

call venv\Scripts\activate.bat
echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Setup complete. Use start_server.bat and run_demo.bat next.
pause
