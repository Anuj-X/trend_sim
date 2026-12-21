"""Scenario levers. Each takes baseline drivers and returns changed drivers."""
import numpy as np
import pandas as pd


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
    if not 0 <= start < len(drivers):
        raise ValueError(f"start must be between 0 and {len(drivers) - 1}.")

    out = drivers.copy()
    active = np.arange(len(out)) >= start
    out["price"] = np.where(active, out["price"] * (1 + price_change), out["price"])
    out["customers"] = np.where(active, out["customers"] * (1 + price_change) ** elasticity, out["customers"])
    return out
