from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from src.costs import CostModel, estimate_costs
from src.data import DataError, get_warnings, load_data
from src.forecast import baseline_drivers, run_forecast, summarize
from src.metrics import payback_month, project_pnl, totals
from src.scenarios import apply_price_change

SAMPLE_DATA = Path(__file__).parent / "data" / "sample_data.csv"
SCENARIO_COLUMNS = ["revenue", "customers", "costs"]  # marketing_spend is optional

st.set_page_config(page_title="Business Trend Simulator", layout="wide")
st.title("Business Trend Simulator")

# ---------- Load data ----------
file = st.sidebar.file_uploader("Upload your CSV (needs a 'month' column)", type="csv")
try:
    df = load_data(file if file else SAMPLE_DATA)
except DataError as e:
    st.error(str(e))
    st.stop()

for message in get_warnings(df):
    st.warning(message)

metric = st.sidebar.selectbox("Baseline chart: what to forecast", df.columns)
horizon = st.sidebar.slider("Months ahead", 3, 24, 12)


@st.cache_data
def cached_forecast(series, periods):
    return run_forecast(series, periods)


@st.cache_data
def cached_drivers(data, periods):
    return baseline_drivers(data, periods)


tab_base, tab_price = st.tabs(["Baseline forecast", "Price change scenario"])

# ---------- Tab 1: baseline forecast ----------
with tab_base:
    band = summarize(cached_forecast(df[metric], horizon))

    fig = go.Figure()
    fig.add_scatter(x=df.index, y=df[metric], name="History", line=dict(color="#444"))
    fig.add_scatter(x=band.index, y=band["high"], line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=band.index, y=band["low"], fill="tonexty", fillcolor="rgba(30,120,255,0.2)",
                    line=dict(width=0), name="Likely range (10-90%)")
    fig.add_scatter(x=band.index, y=band["mid"], name="Baseline forecast", line=dict(color="#1e78ff", dash="dash"))
    fig.update_layout(height=500, yaxis_title=metric, hovermode="x unified")
    st.plotly_chart(fig, width="stretch")

    c1, c2, c3 = st.columns(3)
    c1.metric(f"Last 12 months ({metric})", f"{df[metric].tail(12).sum():,.0f}")
    c2.metric(f"Next {horizon} months, expected", f"{band['mid'].sum():,.0f}")
    c3.metric("Range (10-90%)", f"{band['low'].sum():,.0f} to {band['high'].sum():,.0f}")

# ---------- Tab 2: price change scenario ----------
with tab_price:
    missing = [c for c in SCENARIO_COLUMNS if c not in df.columns]
    if missing:
        st.info(f"Scenarios need these columns in your CSV: {', '.join(SCENARIO_COLUMNS)}. Missing: {', '.join(missing)}.")
        st.stop()

    try:
        drivers = cached_drivers(df, horizon)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    st.markdown("**What if you change your price?** Pick a change and how sensitive your customers are to price.")
    a, b, c = st.columns(3)
    price_pct = a.slider("Price change (%)", -30, 50, 10)
    elasticity = b.number_input(
        "Price elasticity", min_value=-6.0, max_value=0.0, value=-1.2, step=0.1,
        help="How much demand falls when price rises. -0.5: customers barely react (essentials). "
             "-1.0: sales fall by the same % the price rises. -2 or lower: customers react strongly "
             "(many competitors, luxury goods). Not learned from your data; it is your assumption.",
    )
    start = c.slider("Change starts in month", 1, horizon, 1) - 1

    est = estimate_costs(df)
    with st.expander("Cost assumptions (estimated from your history, editable)"):
        fixed = st.number_input("Fixed costs per month", min_value=0.0, value=float(round(est.fixed)),
                                key=f"fixed_{round(est.fixed)}")
        variable = st.number_input("Variable cost per customer", min_value=0.0,
                                   value=float(round(est.variable_per_customer, 2)),
                                   key=f"var_{round(est.variable_per_customer, 2)}")
        if est.r2 is not None:
            st.caption(f"Fit to your history: R² = {est.r2:.2f}. Below about 0.7, treat the split with caution.")
        st.caption("Assumes 'costs' in your CSV excludes marketing_spend. Marketing is held flat at its last-12-month average.")
    cost_model = CostModel(fixed=fixed, variable_per_customer=variable)

    scenario = apply_price_change(drivers, price_pct / 100, elasticity, start)
    base_pnl = project_pnl(drivers, cost_model)
    scen_pnl = project_pnl(scenario, cost_model)
    tb, ts = totals(base_pnl), totals(scen_pnl)

    shown = st.radio("Chart", ["Profit", "Revenue"], horizontal=True)
    col = shown.lower()
    fig2 = go.Figure()
    fig2.add_scatter(x=base_pnl.index, y=base_pnl[col], name="Baseline", line=dict(color="#444", dash="dash"))
    fig2.add_scatter(x=scen_pnl.index, y=scen_pnl[col], name="With price change", line=dict(color="#1e78ff"))
    fig2.update_layout(height=450, yaxis_title=f"{shown} per month", hovermode="x unified")
    st.plotly_chart(fig2, width="stretch")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Revenue ({horizon} mo)", f"{ts['revenue']:,.0f}", f"{ts['revenue'] / tb['revenue'] - 1:+.1%}")
    m2.metric(f"Profit ({horizon} mo)", f"{ts['profit']:,.0f}", f"{ts['profit'] - tb['profit']:+,.0f}")
    m3.metric("Avg customers / month", f"{ts['avg_customers']:,.0f}",
              f"{ts['avg_customers'] / tb['avg_customers'] - 1:+.1%}")
    pay = payback_month(scen_pnl, base_pnl)
    m4.metric("Extra profit starts", pay.strftime("%b %Y") if pay is not None else "Never")

    st.caption("This uses the median baseline forecast. Uncertainty ranges for scenarios arrive with the Monte Carlo step.")
