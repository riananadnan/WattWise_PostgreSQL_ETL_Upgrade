@echo off
REM Starts WattWise: the ML service (in its own window) + the website. Then opens http://localhost:5050
cd /d "%~dp0"
start "WattWise ML service - keep this open" /D "%~dp0wattwise_ml" cmd /k "call venv\Scripts\activate.bat && python -m uvicorn api:app --host 127.0.0.1 --port 8000"
echo Waiting for the ML service to start...
timeout /t 10 /nobreak >nul
start "" http://localhost:5050
cd wattwise_app
echo.
echo The website is running at http://localhost:5050
echo Close this window (and the ML service window) to stop WattWise.
npm start
