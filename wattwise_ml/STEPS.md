# How to run WattWise ML, step by step

The trained models are already in `models/`, so you do NOT need the dataset or retraining to run the app.
Everything works offline. The only thing that needs internet is `pip install` (once).

---

## A. Windows

1. **Install Python 3.11** from https://www.python.org/downloads/release/python-3119/ (Windows installer, 64-bit).
   Tick **"Add python.exe to PATH"** in the installer. TensorFlow does not support 3.13 or 3.14 yet, so it must be 3.11.
2. **Unzip** `wattwise_ml_v3.zip`. Open the `wattwise_ml` folder, click the address bar, type `powershell` and press Enter.
3. **Create the virtual environment** (a private copy of Python for this project):
   ```powershell
   py -3.11 -m venv venv
   venv\Scripts\activate
   ```
   If PowerShell says "running scripts is disabled", run this once, then activate again:
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
   When it works, the prompt starts with `(venv)`.
4. **Install the libraries** (5-10 min, ~1 GB, needs internet once):
   ```powershell
   pip install -r requirements.txt
   ```
5. **Check everything works:**
   ```powershell
   python -m pytest -q tests
   ```
   Expect `... passed`. If anything fails, read the first error line.
6. **Try it offline (no server):**
   ```powershell
   python cli.py demo
   python cli.py daily --kwh 9.1 8.7 10.2 9.8 11.0 10.5 9.9 --home 2bhk
   python cli.py bill --units 280 295 306
   ```
7. **Start the web service** for the Node/React app:
   ```powershell
   python -m uvicorn api:app --port 8000
   ```
   Open http://localhost:8000/docs. Every endpoint has a "Try it out" button. Stop it with Ctrl+C.

## B. Mac (Apple Silicon or Intel)

1. `brew install python@3.11 libomp` (libomp is needed by XGBoost on Mac)
2. In the unzipped `wattwise_ml` folder:
   ```bash
   python3.11 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python -m pytest -q tests
   python cli.py demo
   python -m uvicorn api:app --port 8000
   ```
   Run `source venv/bin/activate` again in every new terminal window.

## C. Connect the Node backend (optional, for the team)

Needs Node.js 18 or newer (`node -v`).

Keep the ML service from step 7 running, then in a second terminal:
```bash
cd examples
npm install
npm start            # backend on http://localhost:5000, talks to the ML service on :8000
```
(If the ML service is somewhere else: `ML_URL=http://host:port npm start` on Mac, or `$env:ML_URL="http://host:port"; npm start` in PowerShell.)
The backend now serves `http://localhost:5000/api/...`. `examples/react_usage.jsx` shows the React side.
To use the ML without the Python web service, see `examples/node_offline_cli.js`.

## D. Retrain from the real data (only if you change the ML)

1. Download `LCL_2013_kWh.csv.zip` (link in `DATASETS.md`) into `data/`.
2. `python train.py --real` (10-15 min on a laptop). This rewrites `models/` and `models/results.json`.
3. `python -m pytest -q tests` again.

Quick check without the dataset: `python train.py --synthetic` trains on fake data in ~2 min, but it **overwrites `models/`**. Re-unzip, or retrain with `--real`, before the demo.

## E. Simulated Pune homes (already built, only rerun if you change them)

`data/pune_sim_daily.csv` is included. To rebuild it you need `data/LCL_2013.csv` (see step D):
```bash
python pune_sim/make_pune_sim.py     # ~15 s
python pune_sim/check_pune_sim.py    # calibration table + figures
python pune_sim/stress_test_pune.py  # ~1 min
python pune_sim/check_like_yours.py  # ~1 min
python cli.py like --units 140 150 210 --last-month 4 --ac yes
```

## Common problems

| Problem | Fix |
|---|---|
| `No matching distribution found for tensorflow` | You are not on Python 3.11. Check `python --version` inside the venv. |
| `externally-managed-environment` (Mac) | You forgot to activate the venv. |
| XGBoost error mentioning `libomp` (Mac) | `brew install libomp` |
| `Model file missing ... Run python train.py first` | The `models/` folder is missing. Re-unzip, or run `python train.py --real`. |
| `uvicorn` starts but uses the wrong Python | Always start it as `python -m uvicorn ...` from inside the venv. |
| Port 8000 already in use | `python -m uvicorn api:app --port 8001` |
| Lines like `oneDNN custom operations are on` or `Could not find cuda drivers` | Harmless TensorFlow info. It just means no graphics card is used. The JSON output is unaffected. |
