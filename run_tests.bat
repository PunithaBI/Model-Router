@echo off
REM Double-click to run lint + tests with coverage. No server needed.
cd /d "%~dp0"

if not exist venv (
    echo No virtual environment found. Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

if not exist results mkdir results

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HHmmss"') do set TIMESTAMP=%%i
set OUTFILE=results\tests_%TIMESTAMP%.txt

echo Running lint and tests, please wait...
echo Running lint... > "%OUTFILE%"
ruff check app\ tests\ >> "%OUTFILE%" 2>&1
echo. >> "%OUTFILE%"
echo Running tests with coverage... >> "%OUTFILE%"
pytest tests\ -v --cov=app --cov-report=term-missing >> "%OUTFILE%" 2>&1

type "%OUTFILE%"

echo.
echo Results saved to: %OUTFILE%
echo.
pause
