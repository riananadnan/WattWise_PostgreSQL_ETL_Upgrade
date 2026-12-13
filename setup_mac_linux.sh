#!/usr/bin/env bash
# WattWise one-time setup for Mac / Linux.   Run:  bash setup_mac_linux.sh
set -e
cd "$(dirname "$0")"

echo "=== [1/3] Checking Python 3.11 and Node.js ==="
PY=$(command -v python3.11 || true)
if [ -z "$PY" ]; then
  echo "Python 3.11 not found. Mac: brew install python@3.11   Ubuntu: sudo apt install python3.11 python3.11-venv"
  exit 1
fi
command -v node >/dev/null || { echo "Node.js not found. Install the LTS version from https://nodejs.org/"; exit 1; }
"$PY" --version
node -v
if [ "$(uname)" = "Darwin" ] && command -v brew >/dev/null; then
  brew list libomp >/dev/null 2>&1 || brew install libomp   # needed by XGBoost on Mac
fi

echo "=== [2/3] ML service: Python environment + packages (5-10 min) ==="
cd wattwise_ml
[ -d venv ] || "$PY" -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pytest -q tests
deactivate
cd ..

echo "=== [3/3] Website: install + build ==="
cd wattwise_app
npm install
npm run build
cd ..
echo
echo "Setup finished. Now run:  bash start_mac_linux.sh"
