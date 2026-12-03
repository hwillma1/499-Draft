@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo Apple Juice Production Line Demo
echo ========================================

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Run setup_demo.bat first.
    pause
    exit /b 1
)

if not exist "node_red\node_modules\node-red\red.js" (
    echo ERROR: Node-RED is not installed.
    echo Run setup_demo.bat first.
    pause
    exit /b 1
)

echo Starting Flask simulation...
start "Apple Juice Flask" cmd /k "cd /d ""%~dp0"" && "".venv\Scripts\python.exe"" simulation\bridge.py"

echo Starting Node-RED...
start "Apple Juice Node-RED" cmd /k "cd /d ""%~dp0node_red"" && node node_modules\node-red\red.js --userDir . flows.json"

echo.
echo Node-RED will start in safe mode.
echo Open http://127.0.0.1:1880
echo Review the flows, then deploy them.
echo Open the configured FlowFuse dashboard.
echo.
pause