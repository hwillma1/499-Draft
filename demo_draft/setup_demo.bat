@echo off
setlocal
cd /d "%~dp0"

echo Setting up Apple Juice Production Demo...

where py >nul 2>&1
if errorlevel 1 (
    echo Python launcher not found. Install Python first.
    pause
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo npm not found. Install Node.js first.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    py -m venv .venv
    if errorlevel 1 goto :error
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error

cd node_red
if exist package-lock.json (
    call npm ci
) else (
    call npm install
)
if errorlevel 1 goto :error

echo.
echo Setup complete.
pause
exit /b 0

:error
echo Setup failed. Review the errors above.
pause
exit /b 1