import pandas as pd
import pytest

from src.data import DataError, clean_data, get_warnings, load_data

SAMPLE = "data/sample_data.csv"


def make_raw(n=24, **overrides):
    raw = pd.DataFrame({
        "month": pd.date_range("2023-01-01", periods=n, freq="MS"),
        "revenue": range(100, 100 + n),
    })
    for key, value in overrides.items():
        raw[key] = value
    return raw


def test_sample_loads():
    df = load_data(SAMPLE)
    assert len(df) == 36
    assert "revenue" in df.columns
    assert df.index.freqstr == "MS"


def test_missing_month_column():
    with pytest.raises(DataError, match="month"):
        clean_data(make_raw().rename(columns={"month": "date"}))


def test_invalid_date():
    raw = make_raw().astype({"month": "object"})
    raw.loc[3, "month"] = "not a date"
    with pytest.raises(DataError, match="valid dates"):
        clean_data(raw)


def test_duplicate_months():
    raw = pd.concat([make_raw(), make_raw().iloc[[0]]])
    with pytest.raises(DataError, match="Duplicate"):
        clean_data(raw)


def test_too_few_rows():
    with pytest.raises(DataError, match="At least"):
        clean_data(make_raw(n=6))


def test_no_numeric_columns():
    raw = pd.DataFrame({"month": pd.date_range("2023-01-01", periods=24, freq="MS"), "note": ["x"] * 24})
    with pytest.raises(DataError, match="numeric"):
        clean_data(raw)


def test_gap_is_filled():
    raw = make_raw().drop(index=10)  # remove one month
    df = clean_data(raw)
    assert len(df) == 24
    assert not df.isna().any().any()


def test_column_names_are_normalised():
    raw = make_raw().rename(columns={"month": " Month ", "revenue": "Revenue"})
    assert "revenue" in clean_data(raw).columns


def test_short_data_gives_warning():
    assert get_warnings(clean_data(make_raw(n=18)))
    assert not get_warnings(clean_data(make_raw(n=30)))
