"""Idempotent ETL for WattWise simulated Pune daily readings.

Usage: python etl_pipeline.py --init --input data/pune_sim_daily.csv
The source CSV is retained unchanged; raw rows enter Bronze, validated rows enter Silver,
and daily/monthly aggregates are rebuilt in Gold.
"""
import argparse
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from warehouse import get_engine, init_schema

REQUIRED = ["household_id", "date", "daily_kwh", "evening_kwh", "solar_kwh", "baseload_kw",
            "evening_share", "dow", "is_weekend", "has_ac", "is_simulated"]

def extract(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = sorted(set(REQUIRED) - set(df.columns))
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")
    return df[REQUIRED].copy()

def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    raw = df.copy()
    raw["date"] = pd.to_datetime(raw["date"], errors="coerce").dt.date
    numeric = ["daily_kwh", "evening_kwh", "solar_kwh", "baseload_kw", "evening_share", "dow", "is_weekend", "has_ac"]
    for col in numeric:
        raw[col] = pd.to_numeric(raw[col], errors="coerce")
    raw["household_id"] = raw["household_id"].astype("string").str.strip()
    raw["is_simulated"] = raw["is_simulated"].fillna(1).astype(bool)
    before = len(raw)
    valid = raw.dropna(subset=["household_id", "date", "daily_kwh"])
    valid = valid[(valid.household_id != "") & (valid.daily_kwh >= 0)]
    valid = valid.drop_duplicates(subset=["household_id", "date"], keep="last")
    valid = valid[valid.evening_share.isna() | valid.evening_share.between(0, 1)]
    valid = valid[valid.evening_kwh.isna() | (valid.evening_kwh >= 0)]
    valid = valid[valid.solar_kwh.isna() | (valid.solar_kwh >= 0)]
    metrics = {"source_rows": before, "valid_rows": len(valid), "rejected_or_deduplicated_rows": before-len(valid)}
    return valid, metrics

def load(engine, raw: pd.DataFrame, clean: pd.DataFrame, source_file: str) -> None:
    raw_rows = raw.copy()
    raw_rows["reading_date"] = pd.to_datetime(raw_rows["date"], errors="coerce").dt.date
    raw_rows["source_file"] = source_file
    for col in ["is_weekend", "has_ac", "is_simulated"]:
        raw_rows["is_simulated"] = raw_rows["is_simulated"].map(
    lambda x: None if pd.isna(x) else bool(x)
)
    raw_rows = raw_rows.rename(columns={"date": "source_date"})
    # Bronze keeps all source records, including rows rejected from Silver, for traceability.
    raw_rows = raw_rows.rename(columns={"daily_kwh":"daily_kwh", "household_id":"household_id"})
    bronze_cols = ["household_id", "reading_date", "daily_kwh", "evening_kwh", "solar_kwh", "baseload_kw", "evening_share", "dow", "is_weekend", "has_ac", "is_simulated", "source_file"]
    with engine.begin() as conn:
        records = raw_rows[bronze_cols].where(pd.notna(raw_rows[bronze_cols]), None).to_dict("records")
        if records:
            conn.execute(text("""INSERT INTO bronze_daily_readings
            (household_id,reading_date,daily_kwh,evening_kwh,solar_kwh,baseload_kw,evening_share,dow,is_weekend,has_ac,is_simulated,source_file)
            VALUES (:household_id,:reading_date,:daily_kwh,:evening_kwh,:solar_kwh,:baseload_kw,:evening_share,:dow,:is_weekend,:has_ac,:is_simulated,:source_file)
            ON CONFLICT (household_id,reading_date,source_file) DO NOTHING"""), records)
        silver = clean.rename(columns={"date":"reading_date"}).copy()
        silver["is_weekend"] = silver["is_weekend"].map(lambda x: None if pd.isna(x) else bool(x))
        silver["has_ac"] = silver["has_ac"].map(lambda x: None if pd.isna(x) else bool(x))
        silver_cols = ["household_id", "reading_date", "daily_kwh", "evening_kwh", "solar_kwh", "baseload_kw", "evening_share", "dow", "is_weekend", "has_ac", "is_simulated"]
        records = silver[silver_cols].where(pd.notna(silver[silver_cols]), None).to_dict("records")
        if records:
            conn.execute(text("""INSERT INTO silver_daily_readings
            (household_id,reading_date,daily_kwh,evening_kwh,solar_kwh,baseload_kw,evening_share,dow,is_weekend,has_ac,is_simulated)
            VALUES (:household_id,:reading_date,:daily_kwh,:evening_kwh,:solar_kwh,:baseload_kw,:evening_share,:dow,:is_weekend,:has_ac,:is_simulated)
            ON CONFLICT (household_id,reading_date) DO UPDATE SET
            daily_kwh=EXCLUDED.daily_kwh, evening_kwh=EXCLUDED.evening_kwh, solar_kwh=EXCLUDED.solar_kwh,
            baseload_kw=EXCLUDED.baseload_kw, evening_share=EXCLUDED.evening_share, dow=EXCLUDED.dow,
            is_weekend=EXCLUDED.is_weekend, has_ac=EXCLUDED.has_ac, is_simulated=EXCLUDED.is_simulated,
            processed_at=NOW()"""), records)
        conn.execute(text("DELETE FROM gold_daily_usage"))
        conn.execute(text("""INSERT INTO gold_daily_usage
        (reading_date,household_count,total_daily_kwh,average_daily_kwh,average_evening_kwh,average_solar_kwh,simulated_households)
        SELECT reading_date,COUNT(DISTINCT household_id),SUM(daily_kwh),AVG(daily_kwh),AVG(evening_kwh),AVG(solar_kwh),
        COUNT(DISTINCT household_id) FILTER (WHERE is_simulated)
        FROM silver_daily_readings GROUP BY reading_date"""))
        conn.execute(text("DELETE FROM gold_monthly_usage"))
        conn.execute(text("""INSERT INTO gold_monthly_usage
        (usage_year,usage_month,household_count,total_kwh,average_daily_kwh)
        SELECT EXTRACT(YEAR FROM reading_date)::int, EXTRACT(MONTH FROM reading_date)::int,
        COUNT(DISTINCT household_id),SUM(daily_kwh),AVG(daily_kwh)
        FROM silver_daily_readings GROUP BY 1,2"""))

def run(input_path: Path, database_url: str | None = None) -> dict:
    raw = extract(input_path)
    clean, metrics = transform(raw)
    engine = get_engine()
    init_schema(engine)
    load(engine, raw, clean, input_path.name)
    return metrics

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/pune_sim_daily.csv")
    parser.add_argument("--init", action="store_true", help="Create warehouse tables before loading")
    args = parser.parse_args()
    engine = get_engine()
    if args.init:
        init_schema(engine)
    raw = extract(Path(args.input))
    clean, metrics = transform(raw)
    load(engine, raw, clean, Path(args.input).name)
    print("WattWise ETL completed:", metrics)
