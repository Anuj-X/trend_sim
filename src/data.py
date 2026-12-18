"""Loading, cleaning and validating the user's CSV. Knows nothing about Streamlit."""
import pandas as pd

MIN_MONTHS = 12            # below this we refuse to forecast
SEASONAL_MIN_MONTHS = 24   # seasonality needs at least two full years


class DataError(ValueError):
    """The data can't be used. The message is written to be shown to the user."""


def load_data(source) -> pd.DataFrame:
    """Read a CSV (path or uploaded file) and return clean monthly data."""
    try:
        raw = pd.read_csv(source)
    except Exception as e:
        raise DataError(f"Could not read the file as a CSV: {e}") from e
    return clean_data(raw)


def clean_data(raw: pd.DataFrame) -> pd.DataFrame:
    """Validate and tidy: month index, one row per month, numeric columns only."""
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    if "month" not in df.columns:
        raise DataError(f"Missing a 'month' column. Columns found: {list(df.columns)}")

    df["month"] = pd.to_datetime(df["month"], errors="coerce")
    bad = int(df["month"].isna().sum())
    if bad:
        raise DataError(f"{bad} value(s) in 'month' are not valid dates (use e.g. 2024-01-01).")

    df["month"] = df["month"].dt.to_period("M").dt.to_timestamp()  # snap to the 1st of the month
    dupes = df.loc[df["month"].duplicated(), "month"].dt.strftime("%Y-%m").tolist()
    if dupes:
        raise DataError(f"Duplicate months found: {dupes[:5]}")

    df = df.set_index("month").sort_index()
    df = df.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
    if df.empty:
        raise DataError("No numeric columns found besides 'month'.")
    if len(df) < MIN_MONTHS:
        raise DataError(f"Only {len(df)} months of data. At least {MIN_MONTHS} are needed.")

    return df.asfreq("MS").interpolate(limit_direction="both")  # one row per month, gaps filled


def get_warnings(df: pd.DataFrame) -> list[str]:
    """Non-fatal problems the user should know about."""
    warnings = []
    if len(df) < SEASONAL_MIN_MONTHS:
        warnings.append(
            f"Only {len(df)} months of data: seasonality is switched off and the forecast is rough."
        )
    return warnings
