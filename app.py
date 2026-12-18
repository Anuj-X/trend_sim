from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from src.data import DataError, get_warnings, load_data
from src.forecast import run_forecast, summarize

SAMPLE_DATA = Path(__file__).parent / "data" / "sample_data.csv"

st.set_page_config(page_title="Business Trend Simulator", layout="wide")
st.title("Business Trend Simulator")

# ---------- 1. Load data ----------
file = st.sidebar.file_uploader("Upload your CSV (needs a 'month' column)", type="csv")
try:
    df = load_data(file if file else SAMPLE_DATA)
except DataError as e:
    st.error(str(e))
    st.stop()

for message in get_warnings(df):
    st.warning(message)

metric = st.sidebar.selectbox("What to forecast", df.columns)
horizon = st.sidebar.slider("Months ahead", 3, 24, 12)


# ---------- 2. Baseline forecast ----------
@st.cache_data
def cached_forecast(series, periods):
    return run_forecast(series, periods)


band = summarize(cached_forecast(df[metric], horizon))

# ---------- 3. Chart ----------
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
