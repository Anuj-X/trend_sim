"""Turn drivers into a monthly profit-and-loss, and compare scenarios."""
import pandas as pd

from src.costs import CostModel


def _col(drivers: pd.DataFrame, name: str):
    """A driver column if the scenario has it, else zero (baseline has no product columns)."""
    return drivers[name] if name in drivers.columns else 0.0


def project_pnl(drivers: pd.DataFrame, costs: CostModel) -> pd.DataFrame:
    """Monthly P&L: revenue - variable costs - fixed costs - marketing - one-off costs = profit."""
    pnl = pd.DataFrame(index=drivers.index)
    pnl["customers"] = drivers["customers"]
    pnl["price"] = drivers["price"]
    pnl["core_revenue"] = drivers["customers"] * drivers["price"]
    pnl["product_revenue"] = _col(drivers, "product_revenue")
    pnl["revenue"] = pnl["core_revenue"] + pnl["product_revenue"]
    pnl["variable_costs"] = drivers["customers"] * costs.variable_per_customer + _col(drivers, "product_costs")
    pnl["fixed_costs"] = costs.fixed + _col(drivers, "extra_fixed_costs")
    pnl["marketing_spend"] = drivers["marketing_spend"]
    pnl["one_off_costs"] = _col(drivers, "one_off_costs")
    pnl["profit"] = (pnl["revenue"] - pnl["variable_costs"] - pnl["fixed_costs"]
                     - pnl["marketing_spend"] - pnl["one_off_costs"])
    return pnl


def totals(pnl: pd.DataFrame) -> dict:
    """Headline numbers for the whole period."""
    return {
        "revenue": float(pnl["revenue"].sum()),
        "profit": float(pnl["profit"].sum()),
        "avg_customers": float(pnl["customers"].mean()),
        "marketing_spend": float(pnl["marketing_spend"].sum()),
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


def return_per_unit_spend(baseline: pd.DataFrame, scenario: pd.DataFrame):
    """Extra profit (already net of the spend) per 1.00 of extra marketing. None if no extra spend."""
    extra_spend = scenario["marketing_spend"].sum() - baseline["marketing_spend"].sum()
    if extra_spend <= 0:
        return None
    return float((scenario["profit"].sum() - baseline["profit"].sum()) / extra_spend)
