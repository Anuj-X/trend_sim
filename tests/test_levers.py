import numpy as np
import pandas as pd
import pytest

from src.costs import estimate_costs, estimate_marketing_cost_per_customer
from src.data import load_data
from src.forecast import baseline_drivers
from src.metrics import payback_month, project_pnl, return_per_unit_spend, totals
from src.scenarios import (apply_marketing, apply_price_change, apply_product, build_scenario,
                           ramp_multiplier)


@pytest.fixture(scope="module")
def df():
    return load_data("data/sample_data.csv")


@pytest.fixture(scope="module")
def drivers(df):
    return baseline_drivers(df, periods=12, n_sims=100)


@pytest.fixture(scope="module")
def costs(df):
    return estimate_costs(df)


# ---- ramp ----
def test_ramp_shape():
    got = ramp_multiplier(12, start=3, ramp_months=4)
    expected = [0, 0, 0, 0.25, 0.5, 0.75, 1, 1, 1, 1, 1, 1]
    assert got == pytest.approx(expected)


def test_ramp_one_month_is_immediate():
    assert ramp_multiplier(6, start=2, ramp_months=1) == pytest.approx([0, 0, 1, 1, 1, 1])


@pytest.mark.parametrize("start,months", [(0, 1), (0, 12), (5, 3), (11, 6)])
def test_ramp_stays_between_0_and_1_and_never_falls(start, months):
    r = ramp_multiplier(12, start, months)
    assert r.min() >= 0 and r.max() <= 1
    assert (np.diff(r) >= 0).all()


def test_ramp_rejects_zero_months():
    with pytest.raises(ValueError):
        ramp_multiplier(12, 0, 0)


# ---- marketing cost per customer default ----
def test_default_cost_per_customer_is_sensible(df):
    assert 3 < estimate_marketing_cost_per_customer(df) < 8


def test_default_cost_per_customer_none_without_marketing(df):
    assert estimate_marketing_cost_per_customer(df.drop(columns="marketing_spend")) is None


# ---- marketing lever ----
def test_zero_extra_spend_equals_baseline(drivers):
    pd.testing.assert_frame_equal(apply_marketing(drivers, 0.0, 10.0), drivers)


def test_extra_spend_raises_customers_and_marketing(drivers):
    out = apply_marketing(drivers, 1000, 10.0, ramp_months=1)
    assert (out["customers"] > drivers["customers"]).all()
    assert (out["marketing_spend"] == drivers["marketing_spend"] + 1000).all()


def test_ramp_delays_customers_but_not_spend(drivers):
    out = apply_marketing(drivers, 1000, 10.0, start=2, ramp_months=4)
    assert (out["marketing_spend"].iloc[2:] == drivers["marketing_spend"].iloc[2:] + 1000).all()
    gained = (out["customers"] - drivers["customers"]).to_numpy()
    assert gained[:2].sum() == 0
    assert gained[2] < gained[3] < gained[4] < gained[5]
    assert gained[5] == pytest.approx(gained[11])


def test_more_spend_never_loses_customers(drivers):
    low = apply_marketing(drivers, 500, 10.0, ramp_months=1)["customers"]
    high = apply_marketing(drivers, 5000, 10.0, ramp_months=1)["customers"]
    assert (high >= low).all()


def test_diminishing_returns(drivers):
    small = apply_marketing(drivers, 1000, 10.0, ramp_months=1)
    big = apply_marketing(drivers, 10_000, 10.0, ramp_months=1)
    per_unit_small = (small["customers"] - drivers["customers"]).iloc[0] / 1000
    per_unit_big = (big["customers"] - drivers["customers"]).iloc[0] / 10_000
    assert per_unit_big < per_unit_small


def test_first_dollar_costs_about_the_stated_amount(drivers):
    tiny = apply_marketing(drivers, 1.0, 10.0, ramp_months=1)
    assert (tiny["customers"] - drivers["customers"]).iloc[0] == pytest.approx(0.1, rel=0.01)


def test_cheaper_customers_means_more_customers(drivers):
    cheap = apply_marketing(drivers, 1000, 5.0)["customers"]
    dear = apply_marketing(drivers, 1000, 50.0)["customers"]
    assert (cheap > dear).all()


@pytest.mark.parametrize("kwargs", [
    {"extra_spend": -1, "cost_per_customer": 10},
    {"extra_spend": 100, "cost_per_customer": 0},
    {"extra_spend": 100, "cost_per_customer": 10, "start": 12},
    {"extra_spend": 100, "cost_per_customer": 10, "ramp_months": 0},
    {"extra_spend": 100, "cost_per_customer": 10, "half_efficiency_spend": 0},
])
def test_marketing_invalid_inputs_raise(drivers, kwargs):
    with pytest.raises(ValueError):
        apply_marketing(drivers, **kwargs)


# ---- product lever ----
def test_empty_product_equals_baseline_pnl(drivers, costs):
    empty = apply_product(drivers, mature_revenue=0, launch_cost=0)
    pd.testing.assert_frame_equal(project_pnl(empty, costs), project_pnl(drivers, costs))


def test_launch_cost_lands_only_in_launch_month(drivers, costs):
    out = apply_product(drivers, 10_000, launch_cost=7_000, start=3)
    one_off = project_pnl(out, costs)["one_off_costs"]
    assert one_off.iloc[3] == 7_000
    assert one_off.drop(one_off.index[3]).sum() == 0


def test_product_revenue_ramps_to_mature_level(drivers, costs):
    pnl = project_pnl(apply_product(drivers, 10_000, ramp_months=4, start=2), costs)
    rev = pnl["product_revenue"].to_numpy()
    assert rev[:2].sum() == 0
    assert rev[2] == pytest.approx(2_500) and rev[5] == pytest.approx(10_000) and rev[-1] == pytest.approx(10_000)


def test_product_margin_and_running_cost(drivers, costs):
    base = project_pnl(drivers, costs)
    out = project_pnl(apply_product(drivers, 10_000, margin=0.4, ramp_months=1, running_cost=1_000), costs)
    # each month: +10,000 revenue, -6,000 product costs, -1,000 running cost = +3,000 profit
    assert (out["profit"] - base["profit"]).to_numpy() == pytest.approx(np.full(12, 3_000))
    assert (out["revenue"] - base["revenue"]).to_numpy() == pytest.approx(np.full(12, 10_000))


def test_product_payback_waits_for_launch_cost(drivers, costs):
    base = project_pnl(drivers, costs)
    scen = project_pnl(apply_product(drivers, 30_000, margin=0.5, launch_cost=20_000, ramp_months=1), costs)
    # month 0: +15,000 - 20,000 = -5,000. month 1: cumulative +10,000
    assert payback_month(scen, base) == base.index[1]


def test_product_that_never_pays_back(drivers, costs):
    base = project_pnl(drivers, costs)
    scen = project_pnl(apply_product(drivers, 1_000, margin=0.5, launch_cost=500_000), costs)
    assert payback_month(scen, base) is None


@pytest.mark.parametrize("kwargs", [
    {"mature_revenue": -1},
    {"mature_revenue": 100, "margin": 1.5},
    {"mature_revenue": 100, "launch_cost": -5},
    {"mature_revenue": 100, "start": 12},
    {"mature_revenue": 100, "ramp_months": 0},
])
def test_product_invalid_inputs_raise(drivers, kwargs):
    with pytest.raises(ValueError):
        apply_product(drivers, **kwargs)


# ---- combining ----
PRICE = {"price_change": 0.05, "elasticity": -1.0, "start": 1}
MKT = {"extra_spend": 800, "cost_per_customer": 12.0, "start": 2, "ramp_months": 3}
PROD = {"mature_revenue": 9_000, "margin": 0.5, "launch_cost": 4_000, "start": 3, "ramp_months": 4}


def test_no_levers_equals_baseline(drivers):
    pd.testing.assert_frame_equal(build_scenario(drivers), drivers)


def test_combined_equals_applying_one_after_another(drivers):
    manual = apply_product(apply_marketing(apply_price_change(drivers, **PRICE), **MKT), **PROD)
    pd.testing.assert_frame_equal(build_scenario(drivers, PRICE, MKT, PROD), manual)


def test_single_lever_matches_direct_call(drivers):
    pd.testing.assert_frame_equal(build_scenario(drivers, marketing=MKT), apply_marketing(drivers, **MKT))


def test_building_a_scenario_does_not_modify_the_baseline(drivers):
    before = drivers.copy()
    build_scenario(drivers, PRICE, MKT, PROD)
    pd.testing.assert_frame_equal(drivers, before)


# ---- metrics ----
def test_full_profit_identity_with_all_levers(drivers, costs):
    pnl = project_pnl(build_scenario(drivers, PRICE, MKT, PROD), costs)
    expected = (pnl["revenue"] - pnl["variable_costs"] - pnl["fixed_costs"]
                - pnl["marketing_spend"] - pnl["one_off_costs"])
    pd.testing.assert_series_equal(pnl["profit"], expected, check_names=False)
    pd.testing.assert_series_equal(pnl["revenue"], pnl["core_revenue"] + pnl["product_revenue"], check_names=False)


def test_return_per_unit_spend(drivers, costs):
    base = project_pnl(drivers, costs)
    scen = project_pnl(apply_marketing(drivers, 1000, 10.0), costs)
    extra_spend = 1000 * 12
    expected = (totals(scen)["profit"] - totals(base)["profit"]) / extra_spend
    assert return_per_unit_spend(base, scen) == pytest.approx(expected)


def test_return_per_unit_spend_none_without_extra_spend(drivers, costs):
    base = project_pnl(drivers, costs)
    assert return_per_unit_spend(base, base) is None
