@echo off
REM Double-click this to start the API. This IS your "Terminal 1" — leave it open.
cd /d "%~dp0"

if not exist venv (
    echo No virtual environment found. Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat
echo Starting server at http://localhost:8000  (docs at /docs)
echo Press CTRL+C to stop.
echo.
uvicorn app.main:app --reload
