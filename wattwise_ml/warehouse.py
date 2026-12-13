"""WattWise PostgreSQL warehouse access. Existing ML features remain usable without DATABASE_URL."""
import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

DDL = [
"""CREATE TABLE IF NOT EXISTS bronze_daily_readings (
    record_id BIGSERIAL PRIMARY KEY,
    household_id TEXT NOT NULL,
    reading_date DATE NOT NULL,
    daily_kwh DOUBLE PRECISION,
    evening_kwh DOUBLE PRECISION,
    solar_kwh DOUBLE PRECISION,
    baseload_kw DOUBLE PRECISION,
    evening_share DOUBLE PRECISION,
    dow INTEGER,
    is_weekend INTEGER,
    has_ac INTEGER,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    source_file TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (household_id, reading_date, source_file)
)""",
"""CREATE TABLE IF NOT EXISTS silver_daily_readings (
    household_id TEXT NOT NULL,
    reading_date DATE NOT NULL,
    daily_kwh DOUBLE PRECISION NOT NULL CHECK (daily_kwh >= 0),
    evening_kwh DOUBLE PRECISION CHECK (evening_kwh >= 0),
    solar_kwh DOUBLE PRECISION CHECK (solar_kwh >= 0),
    baseload_kw DOUBLE PRECISION CHECK (baseload_kw >= 0),
    evening_share DOUBLE PRECISION CHECK (evening_share BETWEEN 0 AND 1),
    dow INTEGER,
    is_weekend BOOLEAN,
    has_ac BOOLEAN,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (household_id, reading_date)
)""",
"""CREATE TABLE IF NOT EXISTS gold_daily_usage (
    reading_date DATE PRIMARY KEY,
    household_count INTEGER NOT NULL,
    total_daily_kwh DOUBLE PRECISION NOT NULL,
    average_daily_kwh DOUBLE PRECISION NOT NULL,
    average_evening_kwh DOUBLE PRECISION,
    average_solar_kwh DOUBLE PRECISION,
    simulated_households INTEGER NOT NULL,
    refreshed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)""",
"""CREATE TABLE IF NOT EXISTS gold_monthly_usage (
    usage_year INTEGER NOT NULL,
    usage_month INTEGER NOT NULL,
    household_count INTEGER NOT NULL,
    total_kwh DOUBLE PRECISION NOT NULL,
    average_daily_kwh DOUBLE PRECISION NOT NULL,
    refreshed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (usage_year, usage_month)
)""",
"CREATE INDEX IF NOT EXISTS idx_bronze_date ON bronze_daily_readings(reading_date)",
"CREATE INDEX IF NOT EXISTS idx_silver_date ON silver_daily_readings(reading_date)",
]

def get_engine() -> Engine:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Configure PostgreSQL before using warehouse endpoints.")
    # Render may provide postgres://; SQLAlchemy expects postgresql:// (both accepted by modern versions,
    # normalize explicitly for portability).
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return create_engine(url, pool_pre_ping=True, future=True)

def init_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        for statement in DDL:
            conn.execute(text(statement))


def warehouse_summary(engine: Engine) -> dict:
    with engine.connect() as conn:
        counts = {}
        for table in (
            "bronze_daily_readings",
            "silver_daily_readings",
            "gold_daily_usage",
            "gold_monthly_usage",
        ):
            counts[table] = conn.execute(
                text(f"SELECT COUNT(*) FROM {table}")
            ).scalar_one()

        latest = conn.execute(
            text("SELECT MAX(reading_date) FROM silver_daily_readings")
        ).scalar_one()

        daily = conn.execute(text("""
            SELECT
                reading_date,
                household_count,
                total_daily_kwh,
                average_daily_kwh,
                average_evening_kwh,
                average_solar_kwh,
                simulated_households
            FROM gold_daily_usage
            ORDER BY reading_date
        """)).mappings().all()

        monthly = conn.execute(text("""
            SELECT
                usage_year,
                usage_month,
                household_count,
                total_kwh,
                average_daily_kwh
            FROM gold_monthly_usage
            ORDER BY usage_year, usage_month
        """)).mappings().all()

        return {
            "status": "ok",
            "counts": counts,
            "latest_reading_date": latest.isoformat() if latest else None,
            "daily": [
                {
                    **dict(row),
                    "reading_date": row["reading_date"].isoformat(),
                }
                for row in daily
            ],
            "monthly": [dict(row) for row in monthly],
        }
