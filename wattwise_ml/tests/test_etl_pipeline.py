import pandas as pd
from etl_pipeline import REQUIRED, transform

def test_transform_deduplicates_and_rejects_invalid_rows():
    rows = [
        ["H1", "2026-12-01", 5.0, 2.0, 0.5, 0.1, 0.4, 1, 0, 1, 1],
        ["H1", "2026-12-01", 5.5, 2.1, 0.4, 0.1, 0.4, 1, 0, 1, 1],
        ["H2", "not-a-date", 3.0, 1.0, 0.0, 0.1, 0.3, 1, 0, 0, 1],
        ["H3", "2026-12-02", -1.0, 0.2, 0.0, 0.1, 0.2, 2, 0, 0, 1],
    ]
    df = pd.DataFrame(rows, columns=REQUIRED)
    clean, metrics = transform(df)
    assert len(clean) == 1
    assert clean.iloc[0]["daily_kwh"] == 5.5
    assert metrics["source_rows"] == 4
    assert metrics["valid_rows"] == 1

def test_transform_accepts_valid_evening_share_bounds():
    df = pd.DataFrame([["H1", "2026-12-01", 1.0, 0.2, 0.0, 0.1, 1.0, 1, 0, 0, 1]], columns=REQUIRED)
    clean, _ = transform(df)
    assert len(clean) == 1
