# WattWise ML v3.2

Forecasts a household's electricity use from its past readings (ML), then shows what that means for its **MSEDCL bill** and **carbon footprint**, with one tip that saves both.

**Read in this order:**
1. `CONTEXT.md`: what the project is, how the ML works, results, inputs and outputs, what not to claim
2. `STEPS.md`: how to install and run it (Windows and Mac)
3. `API_CONTRACT.md`: what the Node/React app sends and gets back
4. `DATASETS.md`: data links and the sources of every number
5. `DEVELOPMENT_LOG.md`: everything we tried, what failed, and what we changed (read before the viva)

**Quick start** (after the setup in `STEPS.md`):
```bash
python -m pytest -q tests                   # 35 tests
python cli.py demo                          # works offline, no server
python -m uvicorn api:app --port 8000       # web service -> http://localhost:8000/docs
```

Trained models are included in `models/`. The raw dataset is not included (see `DATASETS.md`).

**v3.3 (new):** appliance breakdown accepts BEE star ratings (AC, fridge, ceiling fan) or the label's kWh/year; on the website it sits in an "Advanced" dropdown.

**v3.2:** weekly forecast removed (daily already covers 7 and 30 days ahead); the full website is in `WattWise_full_v3.3.zip`.

**v3.1:** simulated Pune homes made from LCL and published Prayas Pune numbers (`pune_sim/PUNE_SIM.md`), a stress test, and "Homes like yours" (`POST /homes-like-yours`) on the bill screen. **Simulated data is labelled everywhere.**

**v3 changes:**
- daily path (next day / 7 / 30 days), tested on unseen homes, with 80% ranges
- monthly-bill first screen (no ML)
- carbon footprint (CEA factor)
- Rs and kg CO2 on every tip
- meter-reading input
- offline CLI
- Node/React examples
- `/predict` from v2 still works
