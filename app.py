import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

st.set_page_config(page_title="Business Trend Simulator", layout="wide")
st.title("Business Trend Simulator")

# ---------- 1. Load data ----------
file = st.sidebar.file_uploader("Upload your CSV (needs a 'month' column)", type="csv")
df = pd.read_csv(file if file else "sample_data.csv", parse_dates=["month"])
df = df.sort_values("month").set_index("month").asfreq("MS")  # force one row per month
df = df.interpolate()  # fill any gaps in the data

metric = st.sidebar.selectbox("What to forecast", df.select_dtypes("number").columns)
horizon = st.sidebar.slider("Months ahead", 3, 24, 12)

if len(df) < 24:
    st.warning("Less than 24 months of data: seasonality is switched off and the forecast is rough.")


# ---------- 2. Baseline forecast ----------
@st.cache_data
def run_forecast(series: pd.Series, periods: int, n_sims: int = 500) -> pd.DataFrame:
    """Fit a trend+seasonality model, then simulate many possible futures."""
    use_season = len(series) >= 24
    model = ETSModel(
        series,
        error="add",
        trend="add",
        damped_trend=True,  # stops the trend from growing forever
        seasonal="add" if use_season else None,
        seasonal_periods=12 if use_season else None,
    )
    fit = model.fit(disp=False)
    return fit.simulate(nsimulations=periods, anchor="end", repetitions=n_sims, rng=np.random.default_rng(1))


sims = run_forecast(df[metric], horizon)
low, mid, high = sims.quantile(0.10, axis=1), sims.median(axis=1), sims.quantile(0.90, axis=1)

# ---------- 3. Chart ----------
fig = go.Figure()
fig.add_scatter(x=df.index, y=df[metric], name="History", line=dict(color="#444"))
fig.add_scatter(x=high.index, y=high, line=dict(width=0), showlegend=False, hoverinfo="skip")
fig.add_scatter(x=low.index, y=low, fill="tonexty", fillcolor="rgba(30,120,255,0.2)",
                line=dict(width=0), name="Likely range (10-90%)")
fig.add_scatter(x=mid.index, y=mid, name="Baseline forecast", line=dict(color="#1e78ff", dash="dash"))
fig.update_layout(height=500, yaxis_title=metric, hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

c1, c2, c3 = st.columns(3)
c1.metric(f"Last 12 months ({metric})", f"{df[metric].tail(12).sum():,.0f}")
c2.metric(f"Next {horizon} months, expected", f"{mid.sum():,.0f}")
c3.metric("Range (10-90%)", f"{low.sum():,.0f} to {high.sum():,.0f}")
