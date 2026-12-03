
@echo off
setlocal
cd /d "%~dp0.."

echo ==========================================
echo THE CULINARY COLLECTIVE - DEMO SETUP
echo ==========================================

where python >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python was not found.
    pause
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo ERROR: npm was not found.
    pause
    exit /b 1
)

echo.
echo [1/4] Creating Python environment...

if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)

echo.
echo [2/4] Installing Python dependencies...

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

echo.
echo [3/4] Installing Node-RED dependencies...

if exist "package-lock.json" (
    call npm ci
) else (
    call npm install
)

if errorlevel 1 goto failed

echo.
echo [4/4] Preparing Node-RED runtime...

if not exist "node_red_runtime" mkdir node_red_runtime

if not exist "node_red\flows.json" (
    echo ERROR: Exported Node-RED flows are missing.
    pause
    exit /b 1
)

copy /Y "node_red\flows.json" "node_red_runtime\flows.json"

if errorlevel 1 (
    echo ERROR: Could not install Node-RED flows.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo SETUP COMPLETE
echo Run start_demo.bat to launch the demo.
echo ==========================================
pause
exit /b 0

:failed
echo.
echo ERROR: Setup failed. Review the messages above.
pause
exit /b 1

