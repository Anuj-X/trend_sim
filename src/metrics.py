"""Turn drivers into a monthly profit-and-loss, and compare scenarios."""
import pandas as pd

from src.costs import CostModel


def project_pnl(drivers: pd.DataFrame, costs: CostModel) -> pd.DataFrame:
    """Monthly P&L: revenue - variable costs - fixed costs - marketing = profit."""
    pnl = pd.DataFrame(index=drivers.index)
    pnl["customers"] = drivers["customers"]
    pnl["price"] = drivers["price"]
    pnl["revenue"] = drivers["customers"] * drivers["price"]
    pnl["variable_costs"] = drivers["customers"] * costs.variable_per_customer
    pnl["fixed_costs"] = costs.fixed
    pnl["marketing_spend"] = drivers["marketing_spend"]
    pnl["profit"] = pnl["revenue"] - pnl["variable_costs"] - pnl["fixed_costs"] - pnl["marketing_spend"]
    return pnl


def totals(pnl: pd.DataFrame) -> dict:
    """Headline numbers for the whole period."""
    return {
        "revenue": float(pnl["revenue"].sum()),
        "profit": float(pnl["profit"].sum()),
        "avg_customers": float(pnl["customers"].mean()),
    }


def payback_month(scenario: pd.DataFrame, baseline: pd.DataFrame):
    """First month from which the scenario's cumulative extra profit stays above zero.

    Returns a Timestamp, or None if the scenario never ends up ahead of the baseline.
    """
    gain = (scenario["profit"] - baseline["profit"]).cumsum()
    if gain.iloc[-1] <= 0:
        return None
    not_ahead = gain[gain <= 0]
    if not_ahead.empty:
        return gain.index[0]
    return gain.index[gain.index > not_ahead.index[-1]][0]
