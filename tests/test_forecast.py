import pytest

from src.data import load_data
from src.forecast import run_forecast, summarize


@pytest.fixture(scope="module")
def revenue():
    return load_data("data/sample_data.csv")["revenue"]


def test_shape(revenue):
    sims = run_forecast(revenue, periods=12, n_sims=100)
    assert sims.shape == (12, 100)


def test_starts_the_month_after_history(revenue):
    sims = run_forecast(revenue, periods=3, n_sims=50)
    assert sims.index[0] == revenue.index[-1] + revenue.index.freq


def test_same_seed_same_result(revenue):
    a = run_forecast(revenue, n_sims=50, seed=7)
    b = run_forecast(revenue, n_sims=50, seed=7)
    assert a.equals(b)


def test_band_is_ordered(revenue):
    band = summarize(run_forecast(revenue, n_sims=200))
    assert (band["low"] <= band["mid"]).all()
    assert (band["mid"] <= band["high"]).all()


def test_short_series_still_works(revenue):
    sims = run_forecast(revenue.iloc[:18], periods=6, n_sims=50)  # under 24 months: no seasonality
    assert sims.shape == (6, 50)


def test_growing_business_forecasts_growth(revenue):
    mid = summarize(run_forecast(revenue)).loc[:, "mid"]
    assert mid.sum() > revenue.tail(12).sum()
