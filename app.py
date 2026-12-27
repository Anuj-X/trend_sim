from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.costs import CostModel, estimate_costs, estimate_marketing_cost_per_customer
from src.data import DataError, get_warnings, load_data
from src.forecast import baseline_drivers, run_forecast, summarize
from src.metrics import payback_month, project_pnl, return_per_unit_spend, totals
from src.scenarios import build_scenario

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


tab_base, tab_scn = st.tabs(["Baseline forecast", "Scenario builder"])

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

# ---------- Tab 2: scenario builder ----------
with tab_scn:
    missing = [c for c in SCENARIO_COLUMNS if c not in df.columns]
    if missing:
        st.info(f"Scenarios need these columns in your CSV: {', '.join(SCENARIO_COLUMNS)}. Missing: {', '.join(missing)}.")
        st.stop()

    try:
        drivers = cached_drivers(df, horizon)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    base_marketing = float(drivers["marketing_spend"].iloc[0])
    base_revenue = float((drivers["customers"] * drivers["price"]).mean())

    # --- cost assumptions (estimated, editable) ---
    est = estimate_costs(df)
    with st.expander("Cost assumptions (estimated from your history, editable)"):
        fixed = st.number_input("Fixed costs per month", min_value=0.0, value=float(round(est.fixed)),
                                key=f"fixed_{round(est.fixed)}")
        variable = st.number_input("Variable cost per customer", min_value=0.0,
                                   value=float(round(est.variable_per_customer, 2)),
                                   key=f"var_{round(est.variable_per_customer, 2)}")
        if est.r2 is not None:
            st.caption(f"Fit to your history: R² = {est.r2:.2f}. Below about 0.7, treat the split with caution.")
        st.caption("Assumes 'costs' in your CSV excludes marketing_spend. Baseline marketing is held flat at its last-12-month average.")
    cost_model = CostModel(fixed=fixed, variable_per_customer=variable)
    base_pnl = project_pnl(drivers, cost_model)
    tb = totals(base_pnl)

    st.markdown("**Switch on the ideas you want to test.** They are combined into one scenario and compared with doing nothing.")

    # --- idea 1: price ---
    with st.expander("Price change", expanded=True):
        use_price = st.checkbox("Include this idea", value=True, key="use_price")
        a, b, c = st.columns(3)
        price_pct = a.slider("Price change (%)", -30, 50, 10, key="price_pct")
        elasticity = b.number_input(
            "Price elasticity", min_value=-6.0, max_value=0.0, value=-1.2, step=0.1, key="elasticity",
            help="How much demand falls when price rises. -0.5: customers barely react (essentials). "
                 "-1.0: sales fall by the same % the price rises. -2 or lower: customers react strongly "
                 "(many competitors, luxury goods). Not learned from your data; it is your assumption.",
        )
        price_start = c.slider("Starts in month", 1, horizon, 1, key=f"price_start_{horizon}") - 1
    price_args = dict(price_change=price_pct / 100, elasticity=elasticity, start=price_start)

    # --- idea 2: marketing ---
    cac_est = estimate_marketing_cost_per_customer(df)
    default_extra = float(max(100.0, round(base_marketing * 0.2, -2))) if base_marketing > 0 else 1000.0
    default_cac = round(cac_est, 2) if cac_est else 50.0
    default_half = float(round(base_marketing)) if base_marketing > 0 else 1000.0
    with st.expander("Marketing push"):
        use_mkt = st.checkbox("Include this idea", value=False, key="use_mkt")
        if cac_est is None:
            st.warning("Your data has no usable marketing_spend history, so there is no starting estimate. Enter your own cost per new customer.")
        a, b, c = st.columns(3)
        extra_spend = a.number_input("Extra spend per month", min_value=0.0, value=default_extra, step=100.0,
                                     key=f"mkt_spend_{default_extra}")
        cac = b.number_input(
            "Cost per new customer", min_value=0.01, value=float(default_cac), step=0.5, key=f"mkt_cac_{default_cac}",
            help="Starting value = last-12-month marketing spend / customers served. It is an optimistic "
                 "starting point, not a measurement: it treats every customer as won by marketing, and it is "
                 "an average, while the next customer costs more. Raise it until it matches your real experience.",
        )
        mkt_start = c.slider("Starts in month", 1, horizon, 1, key=f"mkt_start_{horizon}") - 1
        d, e = st.columns(2)
        mkt_ramp = d.slider("Months until full effect", 1, 12, 3, key="mkt_ramp",
                            help="Spend starts immediately, but customers arrive gradually.")
        half = e.number_input("Extra spend where returns halve", min_value=1.0, value=default_half, step=100.0,
                              key=f"mkt_half_{default_half}",
                              help="Diminishing returns: at this much extra monthly spend, each unit buys only half as many customers as the first units did.")
    mkt_args = dict(extra_spend=extra_spend, cost_per_customer=cac, start=mkt_start,
                    ramp_months=mkt_ramp, half_efficiency_spend=half)
    if use_mkt:
        try:
            mkt_only = project_pnl(build_scenario(drivers, marketing=mkt_args), cost_model)
            ret = return_per_unit_spend(base_pnl, mkt_only)
            if ret is not None:
                st.info(f"Over {horizon} months, every 1.00 of extra marketing adds **{ret:+.2f}** of profit after paying for itself. "
                        "A very high figure usually means the cost per new customer is set too low.")
        except ValueError:
            pass

    # --- idea 3: new product ---
    default_rev = float(max(1000.0, round(base_revenue * 0.1, -3)))
    with st.expander("New product launch"):
        use_prod = st.checkbox("Include this idea", value=False, key="use_prod")
        a, b, c = st.columns(3)
        mature_rev = a.number_input("Monthly revenue once mature", min_value=0.0, value=default_rev, step=1000.0,
                                    key=f"prod_rev_{default_rev}")
        margin_pct = b.slider("Margin on product revenue (%)", 0, 100, 40, key="prod_margin",
                              help="Share of the product's revenue left after its own direct costs.")
        launch_cost = c.number_input("One-off launch cost", min_value=0.0, value=default_rev * 2, step=1000.0,
                                     key=f"prod_launch_{default_rev}")
        d, e, f = st.columns(3)
        prod_start = d.slider("Launches in month", 1, horizon, min(3, horizon), key=f"prod_start_{horizon}") - 1
        prod_ramp = e.slider("Months to reach full revenue", 1, 12, 6, key="prod_ramp")
        running = f.number_input("Extra running cost per month", min_value=0.0, value=0.0, step=500.0, key="prod_running",
                                 help="Staff, licences or other fixed costs that start at launch.")
    prod_args = dict(mature_revenue=mature_rev, margin=margin_pct / 100, launch_cost=launch_cost,
                     ramp_months=prod_ramp, start=prod_start, running_cost=running)

    # --- build and compare ---
    ideas = {"Price change": ("price", price_args, use_price),
             "Marketing push": ("marketing", mkt_args, use_mkt),
             "New product": ("product", prod_args, use_prod)}
    chosen = {name: (key, args) for name, (key, args, on) in ideas.items() if on}

    if not chosen:
        st.info("Switch on at least one idea above to see a comparison.")
        st.stop()

    try:
        scenario = build_scenario(drivers, **{key: args for key, args in chosen.values()})
        scen_pnl = project_pnl(scenario, cost_model)
        alone = {name: totals(project_pnl(build_scenario(drivers, **{key: args}), cost_model))["profit"] - tb["profit"]
                 for name, (key, args) in chosen.items()}
    except ValueError as e:
        st.error(str(e))
        st.stop()
    ts = totals(scen_pnl)

    shown = st.radio("Chart", ["Profit", "Revenue"], horizontal=True)
    col = shown.lower()
    fig2 = go.Figure()
    fig2.add_scatter(x=base_pnl.index, y=base_pnl[col], name="Baseline", line=dict(color="#444", dash="dash"))
    fig2.add_scatter(x=scen_pnl.index, y=scen_pnl[col], name="With your ideas", line=dict(color="#1e78ff"))
    fig2.update_layout(height=450, yaxis_title=f"{shown} per month", hovermode="x unified")
    st.plotly_chart(fig2, width="stretch")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Revenue ({horizon} mo)", f"{ts['revenue']:,.0f}", f"{ts['revenue'] / tb['revenue'] - 1:+.1%}")
    m2.metric(f"Profit ({horizon} mo)", f"{ts['profit']:,.0f}", f"{ts['profit'] - tb['profit']:+,.0f}")
    m3.metric("Avg customers / month", f"{ts['avg_customers']:,.0f}",
              f"{ts['avg_customers'] / tb['avg_customers'] - 1:+.1%}")
    pay = payback_month(scen_pnl, base_pnl)
    m4.metric("Extra profit starts", pay.strftime("%b %Y") if pay is not None else "Never")

    if len(chosen) > 1:
        st.markdown("**What each idea adds on its own, versus all together**")
        rows = [{"Idea": name, f"Extra profit ({horizon} mo)": f"{v:+,.0f}"} for name, v in alone.items()]
        rows.append({"Idea": "All together", f"Extra profit ({horizon} mo)": f"{ts['profit'] - tb['profit']:+,.0f}"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("The ideas interact (for example, a higher price changes what each extra customer is worth), so the parts need not add up to the total.")

    st.caption("This uses the median baseline forecast. Uncertainty ranges for scenarios arrive with the Monte Carlo step.")
