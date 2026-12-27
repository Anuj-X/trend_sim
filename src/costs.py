"""Splits historical costs into a fixed part and a part that grows with customers."""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CostModel:
    fixed: float                  # per month, whatever the volume
    variable_per_customer: float  # extra cost for each customer served
    r2: float | None = None       # how well the straight line fits the history (0 to 1)


def estimate_costs(df: pd.DataFrame) -> CostModel:
    """Fit costs = fixed + variable_per_customer x customers on past months."""
    customers = df["customers"].to_numpy(float)
    costs = df["costs"].to_numpy(float)

    if np.ptp(customers) == 0:  # customers never changed, so the split can't be learned
        return CostModel(fixed=float(costs.mean()), variable_per_customer=0.0)

    slope, intercept = np.polyfit(customers, costs, 1)
    residual = ((costs - (slope * customers + intercept)) ** 2).sum()
    total = ((costs - costs.mean()) ** 2).sum()
    r2 = float(1 - residual / total) if total > 0 else None
    return CostModel(fixed=max(float(intercept), 0.0), variable_per_customer=max(float(slope), 0.0), r2=r2)


def estimate_marketing_cost_per_customer(df: pd.DataFrame) -> float | None:
    """A rough starting value: last-12-month marketing spend / customers served.

    This is an OPTIMISTIC proxy, not a measurement: it treats every customer as won
    by marketing, and it is an average (the next customer costs more than the average one).
    Returns None when the data can't support it.
    """
    if "marketing_spend" not in df.columns:
        return None
    last = df.tail(12)
    spend, customers = last["marketing_spend"].sum(), last["customers"].sum()
    if spend <= 0 or customers <= 0:
        return None
    return float(spend / customers)
