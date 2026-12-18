"""Creates data/sample_data.csv: 3 years of fake monthly business data."""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
months = pd.date_range("2023-01-01", periods=36, freq="MS")
t = np.arange(36)

season = 1 + 0.25 * np.sin((months.month - 3) / 12 * 2 * np.pi)  # peak in summer
revenue = (50000 + 900 * t) * season * rng.normal(1, 0.04, 36)    # growth * season * noise
marketing = 5000 + rng.normal(0, 400, 36)
costs = revenue * 0.62 + 8000 + rng.normal(0, 1000, 36)
customers = (revenue / 85).astype(int)

df = pd.DataFrame({
    "month": months,
    "revenue": revenue.round(0),
    "costs": costs.round(0),
    "customers": customers,
    "marketing_spend": marketing.round(0),
})
Path("data").mkdir(exist_ok=True)
df.to_csv("data/sample_data.csv", index=False)
print(df.head())
