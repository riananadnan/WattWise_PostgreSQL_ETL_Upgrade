# How to launch WattWise (website + ML)

WattWise has two parts that run side by side:

```
Browser  ──►  wattwise_app  (Node + Express, port 5050)  ──►  wattwise_ml  (Python FastAPI, port 8000)
              serves the React website                        forecasts, bill, carbon, tips,
              forwards /api/... calls                         "homes like yours"
```

You open **http://localhost:5050**. The website talks only to the Node server, which talks to the ML service.

---

## 1. Install these once

| Tool | Version | Download |
|---|---|---|
| Python | **3.11** exactly (TensorFlow needs it) | https://www.python.org/downloads/release/python-3119/ (Windows: tick **"Add python.exe to PATH"**) |
| Node.js | 18 or newer (LTS) | https://nodejs.org/ |

Mac: `brew install python@3.11 libomp`.

## 2. Set up (once, ~10 minutes)

Unzip `WattWise_full_v3.3.zip` somewhere **without spaces in the path** (e.g. `C:\WattWise` or `~/WattWise`).

- **Windows:** double-click `setup_windows.bat`
- **Mac / Linux:** open a terminal in the folder and run `bash setup_mac_linux.sh`

It creates the Python environment, installs everything, runs the 35 ML tests (they should all pass), and builds the website.

## 3. Start everything (every time)

- **Windows:** double-click `start_windows.bat`. A second window opens for the ML service; keep both open.
- **Mac / Linux:** `bash start_mac_linux.sh` (Ctrl+C stops both)

Your browser opens **http://localhost:5050**. The top-right badge should say **"Model online"** (green).
Try each tab with **"Try a sample home"**.

To stop: close the windows (Windows) or press Ctrl+C (Mac/Linux).

---

## Manual start (if the scripts don't work, or to see what they do)

Two terminals.

**Terminal 1: ML service**
```bash
cd wattwise_ml
venv\Scripts\activate            # Windows
source venv/bin/activate         # Mac/Linux
python -m uvicorn api:app --port 8000
```
Check: http://localhost:8000/docs shows the API.

**Terminal 2: website**
```bash
cd wattwise_app
npm install          # first time only
npm run build        # first time, and after any change in src/
npm start
```
Open http://localhost:5050

## Show it on other devices (same Wi-Fi)

With everything running, find your laptop's IP address (`ipconfig` on Windows, `ipconfig getifaddr en0` on Mac),
e.g. `192.168.1.23`. Phones on the same Wi-Fi can open `http://192.168.1.23:5050`.
Windows may ask to allow Node.js through the firewall: allow it on **private networks**.

## For the frontend team: live editing

```bash
cd wattwise_app
npm start            # terminal A: backend on :5050 (ML service must be running too)
npm run dev          # terminal B: hot-reloading site on http://localhost:5173
```
Edit files in `wattwise_app/src/`. Run `npm run build` when done so `npm start` serves the new version.
See `wattwise_app/README.md` for the file layout.

---

## Putting it online (optional, for the final demo)

`render.yaml` describes two services for **Render** (render.com):
1. Push this folder to a GitHub repo.
2. Render → **New → Blueprint** → pick the repo. It creates `wattwise-ml` (Python) and `wattwise-app` (Node).
3. When `wattwise-ml` is live, copy its URL (e.g. `https://wattwise-ml.onrender.com`) into the **`ML_URL`** environment variable of `wattwise-app`, then redeploy `wattwise-app`.

Things to know (we have **not** tested this deployment ourselves):
- The ML service loads TensorFlow and needs **about 1 GB of RAM**. Render's free tier (512 MB) will probably run out of memory, so use a paid "Starter" instance or run it on a laptop for the demo.
- Free services sleep after 15 minutes idle; the first request then takes ~1 minute.
- **For the review/viva, running locally (steps 2-3) is the safest option.** No internet needed after setup, except for the web fonts.

---

## Problems

| Problem | Fix |
|---|---|
| Badge says **"Model offline"** | The ML service isn't running or crashed. Look at its window/terminal for the error. Start it (Terminal 1 above). The page reconnects by itself. |
| `py -3.11` not found / `No matching distribution found for tensorflow` | Python 3.11 isn't installed or isn't the one used. Install 3.11 and run setup again. |
| XGBoost error mentioning `libomp` (Mac) | `brew install libomp` |
| `npm` not recognised | Install Node.js, then open a **new** terminal. |
| "The website is not built yet" | `cd wattwise_app` then `npm run build` |
| Port 5050 or 8000 already in use | Run the site on another port: `PORT=5060 npm start` (Mac/Linux) or `set PORT=5060 && npm start` (Windows), then open that port. For the ML service: `--port 8001`, then start the site with `ML_URL=http://localhost:8001 npm start` (Windows: `set ML_URL=http://localhost:8001 && npm start`). |
| ML window shows `oneDNN` / `cuda` lines | Harmless TensorFlow info. |
| First forecast is slow (5-10 s) | The forecast model loads on first use. Later ones are fast. |
| Fonts look plain | No internet for Google Fonts. Everything else still works. |

## What's in this folder

| Path | What |
|---|---|
| `wattwise_ml/` | ML service: models, API, tests, docs (`CONTEXT.md` first), simulated Pune homes (`pune_sim/`, `data/pune_sim_*.csv`) |
| `wattwise_app/` | Website: React frontend (`src/`), Node backend (`server.js`), built site (`dist/`) |
| `setup_*`, `start_*` | One-click setup / start scripts |
| `render.yaml` | Optional online deployment |
| `LAUNCH.md` | This file |


## PostgreSQL warehouse and ETL (optional upgrade)

See `WAREHOUSE_ETL_GUIDE.md` for the PostgreSQL setup, Bronze/Silver/Gold schema, ETL command, and warehouse API endpoints. The original application can still run without PostgreSQL.
