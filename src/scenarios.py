"""Scenario levers. Each takes baseline drivers and returns changed drivers (never modifies the input).

Levers are applied in a fixed order by build_scenario(): price -> marketing -> product.
"""
import numpy as np
import pandas as pd


def ramp_multiplier(n: int, start: int = 0, ramp_months: int = 1) -> np.ndarray:
    """0 before `start`, then climbs in equal steps to 1 over `ramp_months`, then stays at 1.

    ramp_months=1 means full effect immediately from the start month.
    """
    if ramp_months < 1:
        raise ValueError("ramp_months must be at least 1.")
    t = np.arange(n)
    return np.where(t >= start, np.minimum(1.0, (t - start + 1) / ramp_months), 0.0)


def _check_start(drivers: pd.DataFrame, start: int) -> None:
    if not 0 <= start < len(drivers):
        raise ValueError(f"start must be between 0 and {len(drivers) - 1}.")


def _add_to(out: pd.DataFrame, column: str, values) -> None:
    """Add values to a column, creating it (as zeros) if it doesn't exist yet."""
    existing = out[column] if column in out.columns else 0.0
    out[column] = existing + values


# ---------------------------------------------------------------- price
def apply_price_change(drivers: pd.DataFrame, price_change: float, elasticity: float = -1.2,
                       start: int = 0) -> pd.DataFrame:
    """Change the price and let demand react.

    price_change: +0.10 means a 10% price rise.
    elasticity:   customers change by (1 + price_change) ** elasticity. Must be 0 or negative.
    start:        month index (0 = first forecast month) when the change begins.
    """
    if price_change <= -1:
        raise ValueError("price_change must be above -100%.")
    if elasticity > 0:
        raise ValueError("elasticity should be zero or negative (higher prices lower demand).")
    _check_start(drivers, start)

    out = drivers.copy()
    active = np.arange(len(out)) >= start
    out["price"] = np.where(active, out["price"] * (1 + price_change), out["price"])
    out["customers"] = np.where(active, out["customers"] * (1 + price_change) ** elasticity, out["customers"])
    return out


# ------------------------------------------------------------ marketing
def apply_marketing(drivers: pd.DataFrame, extra_spend: float, cost_per_customer: float,
                    start: int = 0, ramp_months: int = 3,
                    half_efficiency_spend: float | None = None) -> pd.DataFrame:
    """Spend more on marketing and win extra customers, with a delay and diminishing returns.

    extra_spend:           extra marketing per month, from `start` onward (paid immediately).
    cost_per_customer:     what one new customer costs for the first small bit of extra spend.
    ramp_months:           months until customers arrive at full rate (spend starts immediately).
    half_efficiency_spend: extra monthly spend at which each unit buys only half as many customers.
                           Defaults to the baseline monthly marketing spend.

    extra customers per month = ramp x (extra_spend / cost_per_customer) / (1 + extra_spend / half_efficiency_spend)
    """
    if extra_spend < 0:
        raise ValueError("extra_spend cannot be negative.")
    if cost_per_customer <= 0:
        raise ValueError("cost_per_customer must be above zero.")
    _check_start(drivers, start)
    if half_efficiency_spend is None:
        half_efficiency_spend = float(drivers["marketing_spend"].mean())
    if half_efficiency_spend <= 0:
        raise ValueError("half_efficiency_spend must be above zero (set it explicitly if baseline marketing is zero).")

    efficiency = 1 / (1 + extra_spend / half_efficiency_spend)
    full_rate_customers = extra_spend / cost_per_customer * efficiency
    ramp = ramp_multiplier(len(drivers), start, ramp_months)
    active = np.arange(len(drivers)) >= start

    out = drivers.copy()
    out["marketing_spend"] = drivers["marketing_spend"] + np.where(active, extra_spend, 0.0)
    out["customers"] = drivers["customers"] + full_rate_customers * ramp
    return out


# -------------------------------------------------------------- product
def apply_product(drivers: pd.DataFrame, mature_revenue: float, margin: float = 0.4,
                  launch_cost: float = 0.0, ramp_months: int = 6, start: int = 0,
                  running_cost: float = 0.0) -> pd.DataFrame:
    """Launch a new product that ramps up to a steady monthly revenue.

    mature_revenue: monthly revenue once fully ramped up.
    margin:         share of product revenue left after its own variable costs (0 to 1).
    launch_cost:    one-off cost paid in the launch month.
    running_cost:   extra fixed cost per month from launch onward (staff, licences...).
    """
    if mature_revenue < 0 or launch_cost < 0 or running_cost < 0:
        raise ValueError("mature_revenue, launch_cost and running_cost cannot be negative.")
    if not 0 <= margin <= 1:
        raise ValueError("margin must be between 0 and 1.")
    _check_start(drivers, start)

    n = len(drivers)
    revenue = mature_revenue * ramp_multiplier(n, start, ramp_months)
    launch = np.zeros(n)
    launch[start] = launch_cost

    out = drivers.copy()
    _add_to(out, "product_revenue", revenue)
    _add_to(out, "product_costs", revenue * (1 - margin))
    _add_to(out, "extra_fixed_costs", np.where(np.arange(n) >= start, running_cost, 0.0))
    _add_to(out, "one_off_costs", launch)
    return out


# ------------------------------------------------------------- combine
def build_scenario(drivers: pd.DataFrame, price: dict | None = None, marketing: dict | None = None,
                   product: dict | None = None) -> pd.DataFrame:
    """Apply the chosen levers in order (price, marketing, product). Each argument is a dict of that lever's inputs."""
    out = drivers.copy()
    if price is not None:
        out = apply_price_change(out, **price)
    if marketing is not None:
        out = apply_marketing(out, **marketing)
    if product is not None:
        out = apply_product(out, **product)
    return out
