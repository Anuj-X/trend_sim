# Trend Simulator

![Tests](https://github.com/Anuj-X/trend_sim/actions/workflows/tests.yml/badge.svg)

Upload past business data, forecast the next year, and test "what-if" ideas.

## Run it
```
pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```

## Run the tests
```
pip install -r requirements-dev.txt
pytest
```

## Project layout
```
app.py            UI only (Streamlit)
src/data.py       load, clean and validate the CSV
src/forecast.py   baseline forecast with a likely range
src/costs.py      splits costs into fixed and per-customer parts
src/scenarios.py  what-if levers: price, marketing, new product, ramp-up
src/metrics.py    profit-and-loss and comparison numbers
docs/model.md     the formulas and assumptions behind scenarios
tests/            pytest tests
data/             sample data (fake)
```

Your CSV needs a `month` column (e.g. `2024-01-01`) plus numeric columns, with at least 12 months of data (24+ recommended). Price scenarios also need `revenue`, `customers` and `costs` columns (`marketing_spend` is optional).

## Status
- v0.1: upload CSV, baseline forecast with range
- v0.2: code split into `src/`, data validation, tests
- v0.3: price-change scenario with baseline vs scenario chart, profit and payback
- v0.4: marketing and new-product levers, combined Scenario builder tab
- Next: Monte Carlo risk ranges
