# WattWise: project context (give this file + the zip to your AI first)

## 1. Background

- **Project:** WattWise, B.Tech Computer Engineering major project, Vishwakarma University, Pune (BTECCE23706, A.Y. 2026-27, Term 1).
- **Team:** 5 people (2 frontend, 2 backend, 1 ML).
- **Type:** ML + web app only. No IoT hardware.
- **Grading:** three CIE reviews (problem/research, design/development, testing/outcome), then the ESE.
  - The ESE needs a live demo, report, source code, user manual, testing report, research paper, PPT and GitHub link.
  - Every member is examined individually in the viva.

**Problem.** Maharashtra households see their electricity use only when the bill arrives. MSEDCL bills on **telescopic slabs**: each slab's rate applies only to the units inside it, and higher slabs cost more per unit. So every unit a family cuts is worth the rate of the top slab it is in. Families have no way to see this coming, no idea of their carbon footprint, and no specific advice.

## 2. Main aim (agreed priorities, most important first)

1. **Past usage in → future usage out (ML).** Forecast a household's electricity use from its own history.
2. **Carbon footprint.** kg CO2 for past and forecast use.
3. **Bill reduction based on the MSEDCL slabs.** Rupees, computed exactly on the real tariff.
4. **Tips that use all of the above.** Each tip shows Rs and kg CO2 saved.
5. **REFIT work.** Optional side experiments only.

## 3. The app screens

| Screen | User gives | They get | ML? |
|---|---|---|---|
| **1. Monthly bill** (first screen) | Units from 1-12 recent bills (+ month of last bill, AC yes/no for "Homes like yours") | Bill broken down by slab, carbon, "each unit you cut saves Rs X", a simple labelled projection, the 4-7% savings line | **No.** Monthly totals can't support an honest weekly forecast, and one year of London months can't teach Pune's seasons. |
| **2. Daily** | 7-28 days of daily kWh (or daily meter readings) | Next day, next 7 days and next 30 days, each with an 80% range; next month's bill + carbon; one tip | **Yes** |

(A weekly forecast existed in v3-v3.1. It was removed in v3.2: its next-week result only tied with "same as last week", and the daily forecast already covers 7 and 30 days.)

Rule we follow: **only show a forecast that was tested on homes the model had never seen.** Anything else is labelled as simple arithmetic.

## 4. How the ML works (workflow)

```
daily meter readings / daily kWh  (app form)
        │
        ▼
features (last 7 days, averages, trend, day of week, evening share, night load)
        │
        ▼
FORECAST MODELS   next day (XGBoost + LSTM), next 7 days, next 30 days (XGBoost)
        │  each predicts the CHANGE from the recent average, then applies it
        ▼
forecast kWh + 80% range  ──►  TARIFF (MSEDCL slabs, ToD rebate)  ──►  Rs
                          ──►  CARBON (CEA 0.727 kg CO2/kWh)      ──►  kg CO2
        │
        ▼
LinUCB BANDIT (contextual bandit) picks the tip type from: usage vs similar homes, evening share,
night load, smart meter yes/no
        │
        ▼
TIP BUILDER: names the appliance (if the optional appliance list was given), Rs + kg CO2 saved
```

**Training data:** 148 real London homes (Low Carbon London, 2013, half-hourly meters). No suitable Indian dataset of this size is openly available.

**Testing:** 5-fold GroupKFold grouped by home. Every test fold is about 30 homes the model never saw, which is exactly a new user's situation (the "cold start").

**Why "predict the change":** homes differ hugely in size but change in similar ways (weekends, cold snaps, trends). Predicting the change from the home's own recent average carries over to new homes much better than predicting raw kWh. How much to trust the ML change, versus just using the average, is decided on held-back *training* homes only.

## 5. Results (unseen homes, mean of 5 folds; WAPE = total error / total use, lower is better)

| Path | Forecast | WattWise ML | Best simple method | Gain |
|---|---|---|---|---|
| Daily | Next day | **18.6%** | 19.8% (average of last 7 days) | 6% better |
| Daily | Next 7 days | **13.2%** | 13.5% (average of last 7 days) | 3% better |
| Daily | Next 30 days | **14.3%** | 14.8% (average of last 7 days) | 4% better |

- **Tip picker (LinUCB):** reaches 95% of the best possible simulated reward. A hand-written rule gets 70%, always saying "reduce load" gets 73%, random gets 36%.
- **Honest reading:** the ML wins are real but modest, largest for the next day. Over longer periods a home's recent average is already a strong guess. Say this plainly in the viva; it shows we tested against proper baselines.
- All numbers are in `models/results.json`. The full table, with RMSE and MAE per fold, is in `models/cv_summary.csv`.

### 5b. Extra checks (v3.1)
- **146 more unseen London homes** (real, never used in training): next day 18.4% vs 19.4%, 7 days 13.1% vs 13.4%, 30 days 13.2% vs 13.5%. Same as cross-validation, so the models hold up.
- **Simulated Pune homes** (LCL homes reshaped to published Prayas Pune averages, 12/12 calibration checks passed): the forecast holds up over most of the year, **but when the AC season ends (June) the 30-day forecast do worse than the simple average** (17.6% vs 16.8%). The model has no season or weather input. Full details: `pune_sim/PUNE_SIM.md`.

## 6. Model inputs (columns) and what each one does

Importance = XGBoost "gain": how much each input helped the model's decisions (% of the total, final models). Full numbers are in `models/results.json → feature_importance_gain_pct`.

**Daily models**

| Input | Meaning | Why it matters | Importance (next day / 7 days / 30 days) |
|---|---|---|---|
| `lag_1` … `lag_7` | kWh 1 to 7 days ago | Recent behaviour; yesterday matters most for tomorrow | lag_1: 11 / 8 / 2 % (all 7 lags together: ~40 / 43 / 37 %) |
| `mean_7` | Average of the last 7 days | The starting point every forecast is a change from | 7 / 6 / 8 % |
| `std_7` | How much the last week jumped around | Jumpy homes are harder to predict | 10 / 6 / 7 % |
| `min_7`, `max_7` | Lowest and highest day last week | Spikes and quiet days | 6+8 / 6+5 / 3+9 % |
| `mean_14`, `mean_28` | 2-week and 4-week averages | Longer-run level | 5+3 / 4+5 / 3+9 % |
| `trend_7_vs_28` | Last week ÷ last 4 weeks | Going up or down; key for longer forecasts | 4 / 12 / 15 % |
| `history_days` | How many days were given (7-28) | Lets one model serve new and old users | 2 / 2 / 2 % |
| `evening_share` | Share of use between 6pm and 10pm | Usage pattern; also drives shift tips | 3 / 4 / 3 % |
| `baseload_kw` | Average power 1am-5am (always-on load) | Fridge and standby level; drives the "always-on" tip | 3 / 5 / 4 % |
| `dow`, `is_weekend` | Day of week of the first forecast day | Weekends differ (matters for tomorrow only) | 5+6 / 2+0 / 1+0 % |

**The LSTM** (next day only) reads the raw last 7 days as a sequence and is blended 50/50 with XGBoost. Blending lowers the big misses (RMSE 3.18 vs 3.23 for XGBoost alone).

**Inputs the user gives that are NOT model features** (on purpose):
- `home_type`: only picks the "similar homes" group for comparison. The London data has no real home types; the 4 groups are usage quartiles labelled 1BHK…Villa.
- `household_size`: stored only.
- `has_smart_meter`: changes the Rs value of shifting use (ToD rebate) and feeds the tip picker.
- `appliances`: optional; only makes the tip name a specific appliance.

## 7. Outputs (what each one means)

See `API_CONTRACT.md` for every field. In short:
- **forecast**: kWh for each period, an 80% range (in testing, 8 out of 10 real values fell inside it), and kg CO2.
- **bill**: next month's bill on the real slabs (energy + wheeling + fixed), slab by slab, plus the cost of one more unit.
- **carbon**: kg CO2 = kWh × 0.727 (CEA, 2023-24).
- **recommendation**: one tip with Rs and kg CO2 saved per month, plus the bandit's confidence for each tip type.
- **expected_savings_if_tips_followed**: "homes that follow tips typically use 4-7% less", from published studies. Always shown as an estimate.
- **peer_group**: you vs similar homes.

## 8. Things we must NOT claim (viva safety)

- The forecasts are **not** trained on Indian homes. They're trained on London 2013; Indian levels and seasons differ.
- The bandit's 95% is on a **simulated** reward, so it shows the bandit can learn, not that people save money.
- The 4-7% saving comes from **other studies**, not WattWise users.
- The appliance breakdown is an **estimate from user inputs** (typical or BEE star-label energy use × hours, scaled to the meter total). It is not measured, not ML, and never compared with other homes. Star values: BEE star-label guide + CSE 2025 AC averages; how each number was derived is in `appliance_catalog.json` → `_star_sources`.
- Load shape **cannot** stand in for appliance data. We tested it on 20 REFIT homes and it failed our pre-set bar (paper, Section VI-G).
- The bill leaves out electricity duty and FAC. Rates are from the March 2025 MERC order; re-check them before the demo.
- Shifting use to daytime saves kg CO2 we **can't** quantify, because CEA gives one yearly average, not hourly figures.
- The **simulated Pune homes are simulated**. They are real London homes reshaped to published Pune averages. They are not Indian readings and never go in the main results table. The app must show their `data_label`.

## 9. Open decisions for the team (TODOs)

1. **Proxy or CORS** (TODO(backend)). Recommended: React → Node backend → ML service. Then no CORS is needed. Otherwise set `ALLOWED_ORIGINS`.
2. **Hosting** (TODO(backend)). The ML service needs Python 3.11 and about 1 GB RAM. Run it on the same machine as the backend, or on a free tier (Render/Railway). Start command: `python -m uvicorn api:app --host 0.0.0.0 --port $PORT`. Ship the `models/` folder.
3. **Peer averages** (TODO(backend)). Once there are real users, compute the average daily kWh per `home_type` from the DB and send it as `peer_mean_kwh`.
4. **Feedback loop** (TODO(backend), optional). Store each tip shown with its context, so the bandit can learn from real outcomes later. Steps are in the comment at the end of `api.py`.
5. **Frontend** (TODO(frontend)):
   - Screen 1 form: monthly units, up to 12.
   - Daily form: 7-28 values, or meter readings.
   - Optional appliance list inside an "Advanced" dropdown, with a BEE star rating for AC, fridge and ceiling fan.
   - Show ranges, and label estimates as estimates.

## 9b. Simulated Pune homes and "Homes like yours" (v3.1)

- 146 unseen LCL homes, kept as they are day to day, but given Pune's usage level, daily shape and season (AC summer), using Prayas smart-meter numbers for Pune city. Every number and assumption is in `pune_sim/pune_targets.json`.
- Used for (1) a stress test of the forecast (paper) and (2) **"Homes like yours"** on the monthly bill screen: `POST /homes-like-yours` matches the user's bills (+ AC yes/no) to the 5 closest simulated homes and shows a typical day and a 12-month outlook with bill, slab and kg CO2. The months the user entered stay exactly as entered.
- Always shown with its `data_label` (based on simulated homes). Its test scores on simulated homes are flattering by construction, so never quote them as accuracy.
- Read `pune_sim/PUNE_SIM.md` before the viva.

## 10. Kept in our back pocket (phase 3, final evaluation; NOT built yet)

- **Simulated appliance dataset:** about 100 entries, generated from typical Indian wattages and usage hours, made as close as possible to readings from an appliance energy meter (smart plug). It must always be **labelled "simulated"** in code, slides and dashboard, and used only to show the pipeline works end to end, never as results.
- **Real check:** 2-4 Wi-Fi smart plugs with energy monitoring on the AC, fridge, geyser and washing machine in team members' homes, logged for 2-3 weeks. This tests the appliance estimate on real Indian appliances.

## 11. Files

| File | Role |
|---|---|
| `engine.py` | All app logic (three screens). Used by both the API and the CLI. |
| `api.py` | FastAPI web service (thin wrapper) |
| `cli.py` | Offline command-line use, no server needed |
| `forecasting_model.py`, `ratio_model.py` | Forecast models, testing, ranges, importance |
| `preprocessing.py` | Cleaning, daily table, features |
| `bandit_recommender.py`, `tips.py` | Tip picker and tip text |
| `tariff.py` + `tariff_config.json` | MSEDCL bill maths |
| `carbon.py` + `carbon_config.json` | Carbon maths and the 4-7% expectation |
| `appliance_estimator.py` + `appliance_catalog.json` | Optional appliance breakdown (with BEE star ratings for AC, fridge, fan) |
| `load_real_lcl.py`, `synthetic_data_generator.py` | Data loading |
| `refit_validation.py` | Optional REFIT check (not run) |
| `similar_homes.py` | "Homes like yours" matching (uses the simulated Pune homes) |
| `pune_sim/` | Simulated Pune homes: builder, calibration check, stress test, `PUNE_SIM.md` |
| `data/pune_sim_daily.csv`, `data/pune_sim_profiles.csv` | The simulated Pune homes (labelled `is_simulated = 1`) and their typical days |
| `train.py` | Retrains everything |
| `tests/` | 35 tests (tariff, carbon, engine, API, CLI, simulated Pune data, homes like yours) |
| `examples/` | Sample requests/responses, Node proxy, Node offline, React snippet |
| `STEPS.md`, `API_CONTRACT.md`, `DATASETS.md`, `requirements.txt`, `openapi.json` | Setup, contract, data links, dependencies, schema |
| `DEVELOPMENT_LOG.md` | Everything we tried, what failed, what we changed (same as paper Section VII) |
| `models/cv_predictions_*.csv` | Every test prediction on unseen homes, per horizon (used for the paper's figures) |
