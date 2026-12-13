@echo off
REM WattWise one-time setup for Windows. Double-click this file (or run it in a terminal).
cd /d "%~dp0"

echo.
echo === [1/3] Checking Python 3.11 and Node.js ===
py -3.11 --version
if errorlevel 1 (
  echo Python 3.11 was not found. Install it from https://www.python.org/downloads/release/python-3119/
  echo and tick "Add python.exe to PATH". Then run this file again.
  pause
  exit /b 1
)
node -v
if errorlevel 1 (
  echo Node.js was not found. Install the LTS version from https://nodejs.org/ then run this file again.
  pause
  exit /b 1
)

echo.
echo === [2/3] ML service: creating the Python environment and installing packages (5-10 min) ===
cd wattwise_ml
if not exist venv py -3.11 -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
  echo Installing Python packages failed. See LAUNCH.md, "Problems".
  pause
  exit /b 1
)
python -m pytest -q tests
call venv\Scripts\deactivate.bat
cd ..

echo.
echo === [3/3] Website: installing and building ===
cd wattwise_app
call npm install
if errorlevel 1 (
  echo npm install failed. See LAUNCH.md, "Problems".
  pause
  exit /b 1
)
call npm run build
cd ..

echo.
echo Setup finished. Now double-click start_windows.bat
pause
