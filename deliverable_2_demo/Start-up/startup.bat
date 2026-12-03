
@echo off
setlocal
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Run setup_demo.bat first.
    pause
    exit /b 1
)

if not exist "node_modules\.bin\node-red.cmd" (
    echo ERROR: Node-RED dependencies are missing.
    echo Run setup_demo.bat first.
    pause
    exit /b 1
)

echo ==========================================
echo THE CULINARY COLLECTIVE
echo Starting Apple Juice Production Demo
echo ==========================================

echo.
echo Starting Python Flask Bridge...

start "Apple Juice Flask Bridge" cmd /k ^
    ""%CD%\.venv\Scripts\python.exe" -m simulation.bridge"

echo.
echo Starting Node-RED...

start "Apple Juice Node-RED" cmd /k ""%CD%\node_modules\.bin\node-red.cmd" --userDir "%CD%\node_red_runtime" --port 1880 "%CD%\node_red_runtime\flows.json""

echo.
echo Flask API:
echo http://127.0.0.1:5000/api/status

echo.
echo Node-RED Editor:
echo http://127.0.0.1:1880

echo.
echo Node-RED Dashboard:
echo http://127.0.0.1:1880/dashboard/apple-juice

echo.
echo Two terminal windows should open.
echo Keep them running during the demonstration.

pause
