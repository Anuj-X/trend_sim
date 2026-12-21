import pandas as pd
import pytest

from src.costs import CostModel, estimate_costs
from src.data import load_data
from src.forecast import baseline_drivers
from src.metrics import payback_month, project_pnl, totals
from src.scenarios import apply_price_change


@pytest.fixture(scope="module")
def df():
    return load_data("data/sample_data.csv")


@pytest.fixture(scope="module")
def drivers(df):
    return baseline_drivers(df, periods=12, n_sims=100)


@pytest.fixture(scope="module")
def costs(df):
    return estimate_costs(df)


# ---- cost model ----
def test_cost_split_is_sensible(costs):
    # sample data was built with fixed ~8,000 and ~52.7 per customer
    assert 3_000 < costs.fixed < 13_000
    assert 45 < costs.variable_per_customer < 60
    assert costs.r2 > 0.9


def test_costs_with_constant_customers_dont_crash():
    df = pd.DataFrame({"customers": [100.0] * 12, "costs": [5000.0] * 12})
    result = estimate_costs(df)
    assert result.fixed == 5000 and result.variable_per_customer == 0


# ---- baseline drivers ----
def test_baseline_drivers_shape(drivers):
    assert list(drivers.columns) == ["customers", "price", "marketing_spend"]
    assert len(drivers) == 12
    assert (drivers["price"] > 0).all()


# ---- price lever ----
def test_zero_change_equals_baseline(drivers):
    pd.testing.assert_frame_equal(apply_price_change(drivers, 0.0), drivers)


def test_price_up_with_negative_elasticity_lowers_customers(drivers):
    out = apply_price_change(drivers, 0.10, elasticity=-1.2)
    assert (out["price"] > drivers["price"]).all()
    assert (out["customers"] < drivers["customers"]).all()


def test_zero_elasticity_keeps_customers(drivers):
    out = apply_price_change(drivers, 0.10, elasticity=0.0)
    pd.testing.assert_series_equal(out["customers"], drivers["customers"])


def test_bigger_elasticity_means_bigger_demand_drop(drivers):
    mild = apply_price_change(drivers, 0.10, elasticity=-0.5)
    harsh = apply_price_change(drivers, 0.10, elasticity=-3.0)
    assert (harsh["customers"] < mild["customers"]).all()


def test_start_month_leaves_earlier_months_unchanged(drivers):
    out = apply_price_change(drivers, 0.10, start=4)
    pd.testing.assert_frame_equal(out.iloc[:4], drivers.iloc[:4])
    assert (out["price"].iloc[4:] > drivers["price"].iloc[4:]).all()


def test_baseline_is_not_modified(drivers):
    before = drivers.copy()
    apply_price_change(drivers, 0.2)
    pd.testing.assert_frame_equal(drivers, before)


@pytest.mark.parametrize("kwargs", [
    {"price_change": -1.0},
    {"price_change": 0.1, "elasticity": 0.5},
    {"price_change": 0.1, "start": 12},
    {"price_change": 0.1, "start": -1},
])
def test_invalid_inputs_raise(drivers, kwargs):
    with pytest.raises(ValueError):
        apply_price_change(drivers, **kwargs)


# ---- metrics ----
def test_profit_identity(drivers, costs):
    pnl = project_pnl(drivers, costs)
    expected = pnl["revenue"] - pnl["variable_costs"] - pnl["fixed_costs"] - pnl["marketing_spend"]
    pd.testing.assert_series_equal(pnl["profit"], expected, check_names=False)


def test_revenue_is_customers_times_price(drivers, costs):
    pnl = project_pnl(drivers, costs)
    pd.testing.assert_series_equal(pnl["revenue"], drivers["customers"] * drivers["price"], check_names=False)


def test_price_rise_with_mild_elasticity_raises_profit(drivers, costs):
    base = project_pnl(drivers, costs)
    scen = project_pnl(apply_price_change(drivers, 0.10, elasticity=-1.2), costs)
    assert totals(scen)["profit"] > totals(base)["profit"]


def test_price_rise_with_very_elastic_demand_loses_money(drivers, costs):
    base = project_pnl(drivers, costs)
    scen = project_pnl(apply_price_change(drivers, 0.10, elasticity=-6.0), costs)
    assert totals(scen)["profit"] < totals(base)["profit"]


def test_payback_none_when_no_change(drivers, costs):
    base = project_pnl(drivers, costs)
    assert payback_month(base, base) is None


def test_payback_none_when_scenario_is_worse(drivers, costs):
    base = project_pnl(drivers, costs)
    worse = project_pnl(apply_price_change(drivers, 0.10, elasticity=-6.0), costs)
    assert payback_month(worse, base) is None


def test_payback_is_first_month_when_gain_is_immediate(drivers, costs):
    base = project_pnl(drivers, costs)
    better = project_pnl(apply_price_change(drivers, 0.10, elasticity=-1.2), costs)
    assert payback_month(better, base) == base.index[0]
