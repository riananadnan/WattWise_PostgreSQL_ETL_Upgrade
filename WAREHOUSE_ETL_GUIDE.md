# WattWise PostgreSQL ETL & Data Warehouse Upgrade

This upgrade adds an optional PostgreSQL warehouse while preserving the existing React, Express, FastAPI and ML routes.

## Architecture

- Bronze: source daily readings as received, with source filename and ingestion timestamp.
- Silver: validated daily household readings, unique by household and date.
- Gold: daily and monthly aggregates for analytics.
- The original Pune simulation CSV files remain unchanged. Their `is_simulated` flag is retained; these are simulated records, not live smart-meter data.

## 1. Start PostgreSQL locally (Mac/Linux)

From the repository root:

```bash
docker compose -f docker-compose.warehouse.yml up -d
```

Local development connection:

```bash
export DATABASE_URL='postgresql+psycopg://wattwise:wattwise_local_dev_only@localhost:5432/wattwise'
```

This password is for local development only. Use a secret environment variable for hosted environments.

## 2. Install the additional Python packages

Activate the existing `wattwise_ml/venv` first, then:

```bash
cd wattwise_ml
pip install SQLAlchemy==2.0.48 'psycopg[binary]==3.2.9'
```

The main `requirements.txt` now includes these dependencies for fresh setups.

## 3. Run the ETL

From `wattwise_ml/` with `DATABASE_URL` set:

```bash
python etl_pipeline.py --init --input data/pune_sim_daily.csv
```

The job loads all source rows to Bronze, validates and deduplicates rows for Silver, and refreshes Gold daily/monthly aggregates. Bronze ingestion is idempotent by household/date/source filename; Silver is upserted by household/date.

Expected output includes source row count, valid row count and rejected/deduplicated count.

## 4. Check warehouse endpoints

Start FastAPI as usual:

```bash
python -m uvicorn api:app --port 8000
```

Then check:

- `http://localhost:8000/warehouse/health`
- `http://localhost:8000/warehouse/summary`

Through the Node proxy, the same endpoints are available at:

- `http://localhost:5050/api/warehouse/health`
- `http://localhost:5050/api/warehouse/summary`

Existing `/bill`, `/forecast/daily`, `/homes-like-yours` and legacy `/predict` behavior is unchanged. The warehouse is optional; existing ML routes do not require PostgreSQL.

## 5. Data model

| Layer | Table | Grain |
|---|---|---|
| Bronze | `bronze_daily_readings` | One source household/date/file row |
| Silver | `silver_daily_readings` | One validated household/date row |
| Gold | `gold_daily_usage` | One aggregate date |
| Gold | `gold_monthly_usage` | One aggregate year/month |

## Notes and limitations

- This first increment warehouses the Pune daily simulation dataset. It does not yet persist individual live website users' form submissions; that should be a separate feature with an explicit user-consent and retention design.
- The existing ML forecasting data flow is not switched to PostgreSQL in this increment. This avoids changing model behavior before parity testing. A subsequent step can read historical household series from Silver after confirming the desired household identity and data contract.
- The `pune_sim_profiles.csv` hourly profile dataset is not loaded in this initial version; it can be added as a separate Bronze/Silver dimension/fact model.
- Gold tables are rebuilt from Silver on each ETL run for simple, reproducible development. For large production workloads, use incremental aggregation and orchestration.
- Never commit `.env` files or production credentials.
