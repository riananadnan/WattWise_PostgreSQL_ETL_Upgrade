# WattWise website (React + Node)

How to run it: see `../LAUNCH.md`. Short version: ML service on :8000, then here `npm install`, `npm run build`, `npm start` → http://localhost:5050.

## How it fits together

```
src/ (React, built by Vite into dist/)  ──fetch("/api/...")──►  server.js (Express :5050)  ──►  ML service :8000
```
- `server.js` serves `dist/` and forwards five API routes to the ML service: `/api/health`, `/api/meta`, `/api/bill`,
  `/api/forecast/daily`, `/api/homes-like-yours`. Settings: `PORT` (default 5050), `ML_URL` (default http://localhost:8000).
- The request/response format of every route is in `../wattwise_ml/API_CONTRACT.md`.

## Files

| File | What |
|---|---|
| `src/App.jsx` | Header, "Model online" badge, tabs (`#bill`, `#daily`, `#how`), footer. All pages stay mounted so inputs survive tab switches. |
| `src/pages/BillPage.jsx` | Screen 1: monthly bills → slab bill, carbon, history chart, savings line, **Homes like yours** (simulated, always labelled) |
| `src/pages/ForecastPage.jsx` | Screen 2 (ML): 7-28 days of kWh or meter readings, optional appliances in an "Advanced" dropdown (BEE star rating for AC / fridge / fan) → tomorrow / 7 / 30 days with ranges, chart, tip, bill, peers, appliance split |
| `src/pages/AboutPage.jsx` | How it works, limits, sources |
| `src/components/ui.jsx` | Cards, stat tiles, slab table, tip card, notices |
| `src/components/charts.jsx` | Recharts charts (bills, 12-month outlook, typical day, forecast with range) |
| `src/components/forecastBits.jsx` | Appliance editor, home size + smart meter inputs, peer card, appliance card, bill tiles |
| `src/api.js`, `src/format.js` | API calls (shows the API's plain-English error messages), ₹/kWh formatting |
| `src/styles.css` | Same dark slate + cyan theme as the team's first site |

## Rules the UI must keep (viva safety)

- "Homes like yours" always shows its `data_label` and the **simulated** badge; simulated months are drawn differently from the user's own bills.
- Forecasts always show their likely range ("8 out of 10 real values fell inside it" in testing).
- The 4-7% savings line is always marked as an estimate from other studies.
- The appliance split is always marked as an estimate.

## TODO (backend team, optional)

- User accounts + saving readings in a database (would sit in `server.js`).
- `POST /feedback` so the tip picker learns from real users (steps at the end of `../wattwise_ml/api.py`).
