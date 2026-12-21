"""Baseline forecast: what happens if the business changes nothing."""
import numpy as np
import pandas as pd
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

from src.data import SEASONAL_MIN_MONTHS


def run_forecast(series: pd.Series, periods: int = 12, n_sims: int = 500, seed: int = 1) -> pd.DataFrame:
    """Fit a trend (+ seasonality) model, then simulate many possible futures.

    Returns a DataFrame: one row per future month, one column per simulation.
    """
    use_season = len(series) >= SEASONAL_MIN_MONTHS
    model = ETSModel(
        series,
        error="add",
        trend="add",
        damped_trend=True,  # stops the trend growing forever
        seasonal="add" if use_season else None,
        seasonal_periods=12 if use_season else None,
    )
    fit = model.fit(disp=False)
    return fit.simulate(
        nsimulations=periods, anchor="end", repetitions=n_sims, rng=np.random.default_rng(seed)
    )


def summarize(sims: pd.DataFrame, low_q: float = 0.10, high_q: float = 0.90) -> pd.DataFrame:
    """Collapse simulations into low / mid / high lines for charting."""
    return pd.DataFrame({
        "low": sims.quantile(low_q, axis=1),
        "mid": sims.median(axis=1),
        "high": sims.quantile(high_q, axis=1),
    })


def baseline_drivers(df: pd.DataFrame, periods: int = 12, n_sims: int = 300) -> pd.DataFrame:
    """The 'change nothing' business, as the drivers a scenario can modify.

    Columns: customers, price (revenue per customer), marketing_spend.
    Uses the median forecast path. Customers and revenue are forecast separately,
    price is derived from them, and marketing is held flat at the last-12-month average.
    """
    customers = summarize(run_forecast(df["customers"], periods, n_sims))["mid"]
    revenue = summarize(run_forecast(df["revenue"], periods, n_sims))["mid"]
    if (customers <= 0).any():
        raise ValueError("The customer forecast reaches zero or below, so a price cannot be derived.")

    marketing = df["marketing_spend"].tail(12).mean() if "marketing_spend" in df.columns else 0.0
    return pd.DataFrame({
        "customers": customers,
        "price": revenue / customers,
        "marketing_spend": marketing,
    })
